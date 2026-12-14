#!/usr/bin/env python3
"""Write LSPServerKit.xcodeproj from the same source lists the GNUmakefiles use.

    python3 .tools/genxcodeproj.py

Regenerate after adding a source file rather than editing project.pbxproj by
hand; object ids are derived from names, so the output is stable and diffs
stay small. GNUstep does not read any of this -- it builds with make.
"""
import hashlib
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def oid(*parts):
    return hashlib.md5("/".join(parts).encode()).hexdigest()[:24].upper()


def make_list(path, var):
    text = open(os.path.join(ROOT, path)).read().replace("\\\n", " ")
    m = re.search(r"^%s\s*\+?=\s*(.*)$" % re.escape(var), text, re.M)
    return m.group(1).split()


# The system's own sources are the POSIX ones here (posix/).
SOURCES = [p.replace("$(LSP_SYSTEM_DIR)", "posix") for p in make_list("GNUmakefile", "LSPServerKit_OBJC_FILES")]
HEADERS = make_list("GNUmakefile", "LSPServerKit_HEADER_FILES")
TESTS = [p.replace("$(LSP_SYSTEM_DIR)", "posix") for p in make_list("Tests/GNUmakefile", "LSPServerKitTests_OBJC_FILES")]

objects = {}
project_id = oid("project")
CONFIGS = ["Common.xcconfig", "Debug.xcconfig", "Release.xcconfig"]


def add(ident, comment, fields):
    objects[ident] = (comment, fields)
    return ident


def q(s):
    if re.match(r"^[A-Za-z0-9_./$]+$", s):
        return s
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def ftype(name):
    return {".m": "sourcecode.c.objc", ".c": "sourcecode.c.c", ".h": "sourcecode.c.h",
            ".xcconfig": "text.xcconfig", ".py": "text.script.python", ".yaml": "text.yaml",
            ".make": "sourcecode.make", ".xib": "file.xib", ".plist": "text.plist.xml", ".json": "text.json"}.get(os.path.splitext(name)[1], "text")


def fileref(path, name, kind):
    return add(oid("ref", path), name, [
        ("isa", "PBXFileReference"),
        ("lastKnownFileType", kind),
        ("name", q(name)),
        ("path", q(path)),
        ("sourceTree", '"<group>"'),
    ])


def folderref(path, name):
    return add(oid("ref", path), name, [
        ("isa", "PBXFileReference"),
        ("lastKnownFileType", "folder"),
        ("name", q(name)),
        ("path", q(path)),
        ("sourceTree", '"<group>"'),
    ])


def product(name, ext, kind):
    return add(oid("product", name), name + ext, [
        ("isa", "PBXFileReference"),
        ("explicitFileType", kind),
        ("includeInIndex", "0"),
        ("path", q(name + ext)),
        ("sourceTree", "BUILT_PRODUCTS_DIR"),
    ])


def buildfile(target, ref, comment, settings=None):
    fields = [("isa", "PBXBuildFile"), ("fileRef", "%s /* %s */" % (ref, comment))]
    if settings:
        fields.append(("settings", settings))
    return add(oid("build", target, ref), comment, fields)


def names(ids):
    return ["%s /* %s */" % (i, objects[i][0]) for i in ids]


def phase(isa, target, name, files):
    return add(oid("phase", target, isa), name, [
        ("isa", isa),
        ("buildActionMask", "2147483647"),
        ("files", names(files)),
        ("runOnlyForDeploymentPostprocessing", "0"),
    ])


def group(key, name, children, path=None):
    fields = [("isa", "PBXGroup"), ("children", names(children))]
    if name:
        fields.append(("name", q(name)))
    if path:
        fields.append(("path", q(path)))
    fields.append(("sourceTree", '"<group>"'))
    return add(oid("group", key), name or "", fields)


cfg_refs = {c: fileref("Xcode/Configs/" + c, c, "text.xcconfig") for c in CONFIGS}

# ---------------------------------------------------------------- files
src_refs = [fileref(p, os.path.relpath(p, "Source/LSPServerKit"), ftype(p)) for p in SOURCES]
header_refs = [fileref("Source/LSPServerKit/include/LSPServerKit/" + h, h, ftype(h)) for h in HEADERS]
test_refs = [fileref("Tests/" + t, t, ftype(t)) for t in TESTS]
test_support = [fileref("Tests/" + h, h, ftype(h)) for h in sorted(p for p in os.listdir(os.path.join(ROOT, "Tests")) if p.endswith(".h"))]

p_fw = product("LSPServerKit", ".framework", "wrapper.framework")
p_tests = product("LSPServerKitTests", ".xctest", "wrapper.cfbundle")

# ---------------------------------------------------------------- phases
fw_headers = phase("PBXHeadersBuildPhase", "LSPServerKit", "Headers",
                   [buildfile("LSPServerKit", r, objects[r][0], "{ATTRIBUTES = (Public, ); }") for r in header_refs])
fw_sources = phase("PBXSourcesBuildPhase", "LSPServerKit", "Sources",
                   [buildfile("LSPServerKit", r, objects[r][0]) for r in src_refs])
fw_frameworks = phase("PBXFrameworksBuildPhase", "LSPServerKit", "Frameworks", [])
t_sources = phase("PBXSourcesBuildPhase", "LSPServerKitTests", "Sources",
                  [buildfile("LSPServerKitTests", r, objects[r][0]) for r in test_refs])
t_frameworks = phase("PBXFrameworksBuildPhase", "LSPServerKitTests", "Frameworks",
                     [buildfile("LSPServerKitTests", p_fw, "LSPServerKit.framework")])

# ---------------------------------------------------------------- groups
g_products = group("products", "Products", [p_fw, p_tests])
g_main = group("main", None, [
    group("source", "LSPServerKit", [group("public", "Public", header_refs)] + src_refs),
    group("tests", "Tests", test_support + test_refs),
    group("configs", "Configs", [cfg_refs[c] for c in CONFIGS]),
    g_products,
])


# ---------------------------------------------------------------- settings
def settings(d):
    return "{\n%s\t\t\t}" % "".join("\t\t\t\t%s = %s;\n" % (k, v) for k, v in sorted(d.items()))


def configs(key, debug, release, base=True):
    ids = []
    for cfg, s in (("Debug", debug), ("Release", release)):
        fields = [("isa", "XCBuildConfiguration")]
        if base:
            fields.append(("baseConfigurationReference",
                           "%s /* %s.xcconfig */" % (cfg_refs[cfg + ".xcconfig"], cfg)))
        fields += [("buildSettings", settings(s)), ("name", cfg)]
        ids.append(add(oid("config", key, cfg), cfg, fields))
    return add(oid("configlist", key), 'Build configuration list for %s' % key, [
        ("isa", "XCConfigurationList"),
        ("buildConfigurations", names(ids)),
        ("defaultConfigurationIsVisible", "0"),
        ("defaultConfigurationName", "Release"),
    ])


FRAMEWORK = {
    "DEFINES_MODULE": "YES",
    "DYLIB_COMPATIBILITY_VERSION": "1",
    "DYLIB_CURRENT_VERSION": "1",
    "DYLIB_INSTALL_NAME_BASE": '"@rpath"',
    "HEADER_SEARCH_PATHS": '("$(SRCROOT)/Source/LSPServerKit/include", "$(SRCROOT)/Source/LSPServerKit/include/LSPServerKit")',
    "INSTALL_PATH": '"$(LOCAL_LIBRARY_DIR)/Frameworks"',
    "LD_RUNPATH_SEARCH_PATHS": '("$(inherited)", "@executable_path/../Frameworks", "@loader_path/Frameworks")',
    "PRODUCT_BUNDLE_IDENTIFIER": "io.github.ashalkhakov.LSPServerKit",
    "SKIP_INSTALL": "YES",
}
TESTS_SETTINGS = {
    "HEADER_SEARCH_PATHS": '("$(SRCROOT)/Tests", "$(SRCROOT)/Source/LSPServerKit/include/LSPServerKit")',
    "LD_RUNPATH_SEARCH_PATHS": '("$(inherited)", "@executable_path/../Frameworks", "@loader_path/../Frameworks")',
    "PRODUCT_BUNDLE_IDENTIFIER": "io.github.ashalkhakov.LSPServerKitTests",
}
cl_project = configs("PBXProject \"LSPServerKit\"", {}, {}, base=False)
cl_fw = configs("PBXNativeTarget \"LSPServerKit\"", FRAMEWORK, FRAMEWORK)
cl_tests = configs("PBXNativeTarget \"LSPServerKitTests\"", TESTS_SETTINGS, TESTS_SETTINGS)


def dependency(target, on_id, on_name):
    proxy = add(oid("proxy", target, on_name), "PBXContainerItemProxy", [
        ("isa", "PBXContainerItemProxy"),
        ("containerPortal", "%s /* Project object */" % project_id),
        ("proxyType", "1"),
        ("remoteGlobalIDString", on_id),
        ("remoteInfo", on_name),
    ])
    return add(oid("dep", target, on_name), "PBXTargetDependency", [
        ("isa", "PBXTargetDependency"),
        ("target", "%s /* %s */" % (on_id, on_name)),
        ("targetProxy", "%s /* PBXContainerItemProxy */" % proxy),
    ])


def target(name, cfglist, phases, deps, prod, ptype, rules=()):
    return add(oid("target", name), name, [
        ("isa", "PBXNativeTarget"),
        ("buildConfigurationList", '%s /* Build configuration list for PBXNativeTarget "%s" */' % (cfglist, name)),
        ("buildPhases", names(phases)),
        ("buildRules", names(rules)),
        ("dependencies", names(deps)),
        ("name", q(name)),
        ("productName", q(name)),
        ("productReference", "%s /* %s */" % (prod, objects[prod][0])),
        ("productType", '"%s"' % ptype),
    ])


t_fw = target("LSPServerKit", cl_fw, [fw_headers, fw_sources, fw_frameworks], [], p_fw,
              "com.apple.product-type.framework")
t_tests = target("LSPServerKitTests", cl_tests, [t_sources, t_frameworks],
                 [dependency("LSPServerKitTests", t_fw, "LSPServerKit")], p_tests,
                 "com.apple.product-type.bundle.unit-test")

add(project_id, "Project object", [
    ("isa", "PBXProject"),
    ("attributes", "{\n\t\t\t\tBuildIndependentTargetsInParallel = 1;\n\t\t\t\tLastUpgradeCheck = 1600;\n\t\t\t}"),
    ("buildConfigurationList", '%s /* Build configuration list for PBXProject "LSPServerKit" */' % cl_project),
    ("compatibilityVersion", '"Xcode 14.0"'),
    ("developmentRegion", "en"),
    ("hasScannedForEncodings", "0"),
    ("knownRegions", ["en", "Base"]),
    ("mainGroup", g_main),
    ("productRefGroup", "%s /* Products */" % g_products),
    ("projectDirPath", '""'),
    ("projectRoot", '""'),
    ("targets", names([t_fw, t_tests])),
])


# ---------------------------------------------------------------- serialise
def value(v, indent):
    if isinstance(v, list):
        if not v:
            return "(\n%s)" % ("\t" * indent)
        inner = "".join("%s%s,\n" % ("\t" * (indent + 1), x) for x in v)
        return "(\n%s%s)" % (inner, "\t" * indent)
    return v


def render():
    by_isa = {}
    for ident, (comment, fields) in objects.items():
        by_isa.setdefault(dict(fields)["isa"], []).append((ident, comment, fields))
    out = ["// !$*UTF8*$!", "{", "\tarchiveVersion = 1;", "\tclasses = {", "\t};",
           "\tobjectVersion = 56;", "\tobjects = {", ""]
    for isa in sorted(by_isa):
        out.append("/* Begin %s section */" % isa)
        for ident, comment, fields in sorted(by_isa[isa]):
            head = "\t\t%s%s = {" % (ident, " /* %s */" % comment if comment else "")
            if isa in ("PBXBuildFile", "PBXFileReference"):
                out.append(head + " " + " ".join("%s = %s;" % (k, value(v, 0)) for k, v in fields) + " };")
            else:
                out.append(head)
                for k, v in fields:
                    out.append("\t\t\t%s = %s;" % (k, value(v, 3)))
                out.append("\t\t};")
        out.append("/* End %s section */" % isa)
        out.append("")
    out += ["\t};", "\trootObject = %s /* Project object */;" % project_id, "}", ""]
    return "\n".join(out)


proj = os.path.join(ROOT, "LSPServerKit.xcodeproj")
os.makedirs(os.path.join(proj, "xcshareddata", "xcschemes"), exist_ok=True)
with open(os.path.join(proj, "project.pbxproj"), "w") as f:
    f.write(render())


# ---------------------------------------------------------------- schemes
def ref(tid, name, product_name):
    return ('<BuildableReference BuildableIdentifier = "primary" BlueprintIdentifier = "%s" '
            'BuildableName = "%s" BlueprintName = "%s" '
            'ReferencedContainer = "container:LSPServerKit.xcodeproj"></BuildableReference>'
            % (tid, product_name, name))


def scheme(name, build, test=None):
    entries = "".join(
        '<BuildActionEntry buildForTesting = "YES" buildForRunning = "YES" buildForProfiling = "YES" '
        'buildForArchiving = "YES" buildForAnalyzing = "YES">%s</BuildActionEntry>' % r for r in build)
    testables = ('<TestableReference skipped = "NO">%s</TestableReference>' % test) if test else ""
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<Scheme LastUpgradeVersion = "1600" version = "1.7">'
           '<BuildAction parallelizeBuildables = "YES" buildImplicitDependencies = "YES">'
           '<BuildActionEntries>%s</BuildActionEntries></BuildAction>'
           '<TestAction buildConfiguration = "Debug" selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB" '
           'selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB" shouldUseLaunchSchemeArgsEnv = "YES">'
           '<Testables>%s</Testables></TestAction>'
           '<LaunchAction buildConfiguration = "Debug" selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB" '
           'selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB" launchStyle = "0" '
           'useCustomWorkingDirectory = "NO" ignoresPersistentStateOnLaunch = "NO" debugDocumentVersioning = "YES" '
           'debugServiceExtension = "internal" allowLocationSimulation = "YES"></LaunchAction>'
           '<ProfileAction buildConfiguration = "Release" shouldUseLaunchSchemeArgsEnv = "YES" savedToolIdentifier = "" '
           'useCustomWorkingDirectory = "NO" debugDocumentVersioning = "YES"></ProfileAction>'
           '<AnalyzeAction buildConfiguration = "Debug"></AnalyzeAction>'
           '<ArchiveAction buildConfiguration = "Release" revealArchiveInOrganizer = "YES"></ArchiveAction>'
           '</Scheme>\n') % (entries, testables)
    with open(os.path.join(proj, "xcshareddata", "xcschemes", name + ".xcscheme"), "w") as f:
        f.write(xml)


fw_ref = ref(t_fw, "LSPServerKit", "LSPServerKit.framework")
tests_ref = ref(t_tests, "LSPServerKitTests", "LSPServerKitTests.xctest")
scheme("LSPServerKit", [fw_ref], test=tests_ref)
print("wrote", proj)
