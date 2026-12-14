//
//  UDLanguageServerTests.m
//  LSPServerKitTests
//

#import <XCTest/XCTest.h>
#import "UDLanguageServer.h"

/// A server with one capability and one request, which records what it is told.
@interface UDProbeLanguageServer : UDLanguageServer
@property (nonatomic, copy) NSArray<NSString *> *changed;
@property (nonatomic) BOOL initialized;
@end

@implementation UDProbeLanguageServer

- (instancetype)initWithName:(NSString *)name {
    if (!(self = [super initWithName:name])) return nil;
    _changed = @[];
    [self.connection setRequestAction:@selector(characterAt:) forMethod:@"probe/characterAt"];
    return self;
}

- (NSDictionary *)capabilities {
    return @{ @"hoverProvider": @YES };
}

- (void)serverWillInitialize {
    self.initialized = self.initializeParams != nil;
}

- (void)documentDidChange:(NSString *)uri {
    self.changed = [self.changed arrayByAddingObject:uri];
}

- (id)characterAt:(NSDictionary *)params {
    NSString *uri = nil;
    NSUInteger index = 0;
    NSString *text = [self textOfPositionParams:params uri:&uri index:&index];
    if (!text || index >= text.length) return [NSNull null];
    return @{ @"uri": uri, @"character": [text substringWithRange:NSMakeRange(index, 1)] };
}

@end

@interface UDLanguageServerTests : XCTestCase
@property (nonatomic, strong) UDProbeLanguageServer *server;
@end

@implementation UDLanguageServerTests

- (void)setUp {
    [super setUp];
    self.server = [[UDProbeLanguageServer alloc] initWithName:@"probe"];
}

- (NSDictionary *)request:(NSString *)method params:(id)params {
    return [self.server.connection replyToMessage:@{ @"jsonrpc": @"2.0", @"id": @1, @"method": method, @"params": params }];
}

- (void)notify:(NSString *)method params:(id)params {
    NSDictionary *reply = [self.server.connection replyToMessage:@{ @"jsonrpc": @"2.0", @"method": method, @"params": params }];
    XCTAssertNil(reply);
}

- (void)testInitializeAnswersTheCapabilitiesWithFullTextSync {
    NSDictionary *reply = [self request:@"initialize" params:@{ @"rootUri": @"file:///project" }];
    XCTAssertTrue(self.server.initialized);
    XCTAssertEqualObjects(self.server.initializeParams[@"rootUri"], @"file:///project");
    XCTAssertEqualObjects(reply[@"result"][@"capabilities"], (@{ @"hoverProvider": @YES, @"textDocumentSync": @1 }));
    XCTAssertEqualObjects(reply[@"result"][@"serverInfo"], @{ @"name": @"probe" });
}

- (void)testShutdownThenExit {
    XCTAssertFalse(self.server.shutDown);
    NSDictionary *reply = [self request:@"shutdown" params:@{}];
    XCTAssertEqualObjects(reply[@"result"], [NSNull null]);
    XCTAssertTrue(self.server.shutDown);
    XCTAssertFalse(self.server.exited);
    [self notify:@"exit" params:@{}];
    XCTAssertTrue(self.server.exited);
}

- (void)testAnOpenDocumentsTextFollowsItsChanges {
    NSString *uri = @"file:///project/a.txt";
    XCTAssertNil([self.server openTextOfDocument:uri]);
    [self notify:@"textDocument/didOpen" params:@{ @"textDocument": @{ @"uri": uri, @"text": @"one" } }];
    XCTAssertEqualObjects([self.server openTextOfDocument:uri], @"one");
    [self notify:@"textDocument/didChange" params:@{ @"textDocument": @{ @"uri": uri },
                                                     @"contentChanges": @[ @{ @"text": @"two" } ] }];
    XCTAssertEqualObjects([self.server openTextOfDocument:uri], @"two");
    XCTAssertEqualObjects([self.server textOfDocument:uri], @"two");
    [self notify:@"textDocument/didClose" params:@{ @"textDocument": @{ @"uri": uri } }];
    XCTAssertNil([self.server openTextOfDocument:uri]);
    XCTAssertEqualObjects(self.server.changed, (@[ uri, uri, uri ]));
}

- (void)testAChangeWithoutTextIsLeftAlone {
    NSString *uri = @"file:///project/a.txt";
    [self notify:@"textDocument/didOpen" params:@{ @"textDocument": @{ @"uri": uri, @"text": @"one" } }];
    [self notify:@"textDocument/didChange" params:@{ @"textDocument": @{ @"uri": uri }, @"contentChanges": @[] }];
    XCTAssertEqualObjects([self.server openTextOfDocument:uri], @"one");
    XCTAssertEqualObjects(self.server.changed, @[ uri ]);
}

- (void)testAPositionsRequestGetsItsDocumentsTextAndIndex {
    NSString *uri = @"file:///project/a.txt";
    [self notify:@"textDocument/didOpen" params:@{ @"textDocument": @{ @"uri": uri, @"text": @"ab\ncd" } }];
    NSDictionary *reply = [self request:@"probe/characterAt"
                                 params:@{ @"textDocument": @{ @"uri": uri }, @"position": @{ @"line": @1, @"character": @1 } }];
    XCTAssertEqualObjects(reply[@"result"], (@{ @"uri": uri, @"character": @"d" }));

    // a document that is not open, and a line past the last
    reply = [self request:@"probe/characterAt"
                   params:@{ @"textDocument": @{ @"uri": @"file:///other" }, @"position": @{ @"line": @0, @"character": @0 } }];
    XCTAssertEqualObjects(reply[@"result"], [NSNull null]);
    reply = [self request:@"probe/characterAt"
                   params:@{ @"textDocument": @{ @"uri": uri }, @"position": @{ @"line": @5, @"character": @0 } }];
    XCTAssertEqualObjects(reply[@"result"], [NSNull null]);
}

- (void)testIndexOfPosition {
    NSString *text = @"ab\ncde\n";
    XCTAssertEqual([UDLanguageServer indexOfPosition:(@{ @"line": @0, @"character": @0 }) inText:text], 0u);
    XCTAssertEqual([UDLanguageServer indexOfPosition:(@{ @"line": @1, @"character": @2 }) inText:text], 5u);
    // past a line's end: its end
    XCTAssertEqual([UDLanguageServer indexOfPosition:(@{ @"line": @0, @"character": @9 }) inText:text], 2u);
    // the empty last line
    XCTAssertEqual([UDLanguageServer indexOfPosition:(@{ @"line": @2, @"character": @0 }) inText:text], 7u);
    XCTAssertEqual([UDLanguageServer indexOfPosition:(@{ @"line": @3, @"character": @0 }) inText:text], (NSUInteger)NSNotFound);
    XCTAssertEqual([UDLanguageServer indexOfPosition:(NSDictionary *)@"no" inText:text], (NSUInteger)NSNotFound);
}

- (void)testLocation {
    NSDictionary *location = [UDLanguageServer locationWithURI:@"file:///a" line:2 character:3 length:4];
    XCTAssertEqualObjects(location, (@{ @"uri": @"file:///a",
                                        @"range": @{ @"start": @{ @"line": @2, @"character": @3 },
                                                     @"end": @{ @"line": @2, @"character": @7 } } }));
}

@end
