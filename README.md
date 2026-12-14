# LSPServerKit

What a language server needs of the
[Language Server Protocol](https://microsoft.github.io/language-server-protocol/),
and a debug adapter of the
[Debug Adapter Protocol](https://microsoft.github.io/debug-adapter-protocol/),
in Objective-C: Foundation and libdispatch only, on macOS, Linux and Windows
(GNUstep).

| | |
|---|---|
| `UDJSONRPCConnection` | JSON-RPC 2.0 over LSP's base protocol (messages framed by `Content-Length`). Each request and notification goes to the action its target registered for the method; a request is answered with what the action returns. |
| `UDLanguageServer` | What every language server does: the lifecycle (`initialize`, `shutdown`, `exit`) and the open documents' text (`textDocument/didOpen`, `didChange` with the full text, `didClose`). A subclass gives its capabilities and registers its requests. |
| `UDDAPConnection` | The Debug Adapter Protocol from the adapter's side: requests go to the action registered for their command and are answered at once or later; events go out whenever the adapter has them. |
| `UDStandardStreamsForMessages()` | The standard input and output made to carry bytes (Windows opens them as text). |

## A language server

```objc
#import <LSPServerKit/LSPServerKit.h>

@interface MyServer : UDLanguageServer
@end

@implementation MyServer

- (instancetype)initWithName:(NSString *)name {
    if (!(self = [super initWithName:name])) return nil;
    [self.connection setRequestAction:@selector(hover:) forMethod:@"textDocument/hover"];
    return self;
}

- (NSDictionary *)capabilities {
    return @{ @"hoverProvider": @YES };
}

- (id)hover:(NSDictionary *)params {
    NSString *uri = nil;
    NSUInteger index = 0;
    NSString *text = [self textOfPositionParams:params uri:&uri index:&index];
    if (!text) return [NSNull null];
    return @{ @"contents": [NSString stringWithFormat:@"character %lu", (unsigned long)index] };
}

@end

int main(void) {
    @autoreleasepool {
        UDStandardStreamsForMessages();
        MyServer *server = [[MyServer alloc] initWithName:@"my-server"];
        [server.connection runWithInput:stdin output:stdout];
        return server.shutDown ? 0 : 1;
    }
}
```

## Building

GNUstep (clang and libobjc2), Linux and Windows:

```sh
. /usr/share/GNUstep/Makefiles/GNUstep.sh
make && make check && make install
```

macOS:

```sh
make -f Makefile.apple            # build/LSPServerKit.xcframework
make -f Makefile.apple check
```

The Xcode project is written by `.tools/genxcodeproj.py` from the
GNUmakefiles' source lists; run it after adding a file.

Each release has the library built for Linux (x86_64, aarch64) and Windows,
and the xcframework, for what builds on it (`LSPSERVERKIT_VERSION` in a
client's `.github/pins.env`).

## Licence

MIT. See [LICENSE](LICENSE).
