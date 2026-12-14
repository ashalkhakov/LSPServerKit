# LSPServerKit's tests: an XCTest bundle (GNUstep's tools-xctest).
#
#   make -C Tests run-tests
#   # or from the root: make check

ifeq ($(GNUSTEP_MAKEFILES),)
$(error Set GNUSTEP_MAKEFILES (source GNUstep.sh).)
endif

include $(GNUSTEP_MAKEFILES)/common.make

CC = clang
OBJC = clang

ifneq ($(filter mingw% windows%,$(GNUSTEP_TARGET_OS)),)
LSP_SYSTEM_DIR = windows
else
LSP_SYSTEM_DIR = posix
endif

BUNDLE_NAME = LSPServerKitTests
LSPServerKitTests_NEEDS_GUI = no
LSPServerKitTests_OBJC_FILES = \
	UDDAPConnectionTests.m \
	UDJSONRPCConnectionTests.m \
	UDLanguageServerTests.m \
	$(LSP_SYSTEM_DIR)/UDTestPipe.m

LSPServerKitTests_INCLUDE_DIRS = -I../Source/LSPServerKit/include -I../Source/LSPServerKit/include/LSPServerKit -I.
LSPServerKitTests_LIB_DIRS = -L../obj
LSPServerKitTests_OBJC_LIBS += -lLSPServerKit -lXCTest -ldispatch

ADDITIONAL_OBJCFLAGS += -fobjc-arc -fblocks -fobjc-runtime=gnustep-2.0 \
	-fconstant-string-class=NSConstantString -fobjc-exceptions -Wall -Wno-unused-parameter

XCTEST ?= xctest

.PHONY: run-tests
run-tests: all
	LD_LIBRARY_PATH="$(CURDIR)/../obj$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}" \
	PATH="$(CURDIR)/../obj:$$PATH" $(XCTEST) "$(BUNDLE_NAME).bundle"

-include GNUmakefile.preamble
include $(GNUSTEP_MAKEFILES)/bundle.make
-include GNUmakefile.postamble
