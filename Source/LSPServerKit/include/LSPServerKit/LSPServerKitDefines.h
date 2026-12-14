//
//  LSPServerKitDefines.h
//  LSPServerKit
//
//  What the library exports besides its classes: "export" while it is built
//  as a Windows DLL (the GNUmakefile says so), FOUNDATION_EXPORT's import
//  everywhere else.
//

#import <Foundation/Foundation.h>

#ifndef LSPSERVERKIT_EXPORT
#define LSPSERVERKIT_EXPORT FOUNDATION_EXPORT
#endif
