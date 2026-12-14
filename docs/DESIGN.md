# Design

LSPServerKit's objects are designed by their responsibilities, after
Wirfs-Brock and Wilkerson: each object has a role, knows some things, decides
some things, does some things, and works with a few others.

## Roles

| Role | Here |
|---|---|
| **Information holder** | `UDDAPRequest`: one request of a debug session, and whether it was answered. |
| **Coordinator** | `UDLanguageServer`: a server's lifecycle and its open documents. |
| **Interfacer** | `UDJSONRPCConnection` (LSP's side of the wire), `UDDAPConnection` (DAP's), `UDStandardStreamsForMessages()` (the system's standard streams). |

## Where responsibilities go

- **The wire** (framing, JSON, which message is a request, a response or a
  notification) is the connections' alone. A server or an adapter never
  reads or writes a stream.
- **What a method or a command does** is its target's: it registers an
  action for each, as a control has a target and an action. The connection
  decides only what happens when there is none (LSP: method not found; DAP:
  not supported) and when an action raises (answered as an error; the
  server goes on).
- **When a request is answered** differs between the protocols, and each
  connection has its own way. A language server's action returns its answer.
  A debug adapter's answer often waits on the debuggee, so its action is
  given the `UDDAPRequest`, which is answered once, whenever.
- **The open documents' text** is `UDLanguageServer`'s. A subclass asks for
  it and is told when it changed; it keeps what it derives from the text.
- **What differs between the systems** is in a folder of each one's
  (`posix/`, `windows/`), behind one function. Nothing else asks which
  system it is on.

## Cards

### UDJSONRPCConnection — interfacer

- **Knows:** its target, and the action for each method's requests and
  notifications; where its output goes.
- **Decides:** what a message is; the error a request gets when no action
  answers it, when its action returns an `NSError`, and when it raises.
- **Does:** reads framed messages from a stream until it ends or is
  stopped, hands each to its action, writes the responses; sends
  notifications; frames and unframes one message.

### UDLanguageServer — coordinator

- **Knows:** its name; what `initialize` was sent with; whether `shutdown`
  and `exit` have come; the open documents' text.
- **Decides:** the index in a text of an LSP position.
- **Does:** answers `initialize` with its subclass's capabilities and
  full-text synchronization; keeps the documents' text through `didOpen`,
  `didChange` and `didClose`, and tells its subclass of each change; gives a
  position request's document, text and index.
- **Collaborates with:** `UDJSONRPCConnection`, which its subclass registers
  its own requests on.

### UDDAPConnection — interfacer

- **Knows:** its target and the action for each command; the queue its
  requests are handled on; its output.
- **Decides:** the response to a command with no action, and to one whose
  action raises.
- **Does:** reads messages on a thread of its own and hands each request,
  as a `UDDAPRequest`, to its action on the queue; sends events; tells its
  close target when the input ended.

### UDDAPRequest — information holder

- **Knows:** its command, arguments and sequence number; whether it was
  answered.
- **Does:** sends its response, successful with a body or failed with a
  message, once.
