# LSPServerKit on GNUstep (Linux, Windows): make, make check, make install.
# Requires clang + libobjc2 (the modern runtime); GCC's libobjc will not do.
#
#   . /usr/share/GNUstep/Makefiles/GNUstep.sh
#   make
#   make check
#   make install
#
# Apple's platforms: Makefile.apple.

ifeq ($(GNUSTEP_MAKEFILES),)
$(error Set GNUSTEP_MAKEFILES (source GNUstep.sh).)
endif

include $(GNUSTEP_MAKEFILES)/common.make

CC = clang
OBJC = clang

ifeq ($(findstring gcc,$(CC)),gcc)
$(error LSPServerKit requires clang + libobjc2. GCC's libobjc is the old fragile runtime.)
endif

LIBRARY_NAME = LSPServerKit

# What differs between the systems is in a folder of each one's, beside the
# shared sources: posix/ (Linux, and macOS through Xcode) and windows/.
# Windows: a DLL exports what it marks; the library's constants and
# functions are marked by LSPSERVERKIT_EXPORT (LSPServerKitDefines.h).
ifneq ($(filter mingw% windows%,$(GNUSTEP_TARGET_OS)),)
LSP_SYSTEM_DIR = windows
LSPServerKit_CPPFLAGS += "-DLSPSERVERKIT_EXPORT=__declspec(dllexport) extern"
else
LSP_SYSTEM_DIR = posix
endif

LSPServerKit_NEEDS_GUI = no
LSPServerKit_OBJC_FILES = \
	Source/LSPServerKit/UDDAPConnection.m \
	Source/LSPServerKit/UDJSONRPCConnection.m \
	Source/LSPServerKit/UDLanguageServer.m \
	Source/LSPServerKit/$(LSP_SYSTEM_DIR)/UDStandardStreams.m

LSPServerKit_HEADER_FILES = \
	LSPServerKit.h \
	LSPServerKitDefines.h \
	UDDAPConnection.h \
	UDJSONRPCConnection.h \
	UDLanguageServer.h \
	UDStandardStreams.h

LSPServerKit_HEADER_FILES_DIR = Source/LSPServerKit/include/LSPServerKit
LSPServerKit_HEADER_FILES_INSTALL_DIR = LSPServerKit
LSPServerKit_INCLUDE_DIRS = -ISource/LSPServerKit/include -ISource/LSPServerKit/include/LSPServerKit
LSPServerKit_OBJCFLAGS += -fobjc-arc -fblocks -fobjc-runtime=gnustep-2.0 \
	-fconstant-string-class=NSConstantString -fobjc-exceptions -Wall -Wno-unused-parameter
# UDDAPConnection answers on a dispatch queue.
LSPServerKit_LIBRARIES_DEPEND_UPON += -ldispatch $(FND_LIBS) $(OBJC_LIBS)

-include GNUmakefile.preamble
include $(GNUSTEP_MAKEFILES)/library.make
-include GNUmakefile.postamble

# make check: the tests (Tests/), an XCTest bundle, against the library as
# built here.
check::
	$(MAKE) -C Tests run-tests

after-clean::
	$(MAKE) -C Tests clean
