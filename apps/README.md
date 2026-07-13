# Client applications

Client applications own presentation, client-side state, accessibility, and
component tests. They consume the BFF through versioned contracts or generated
clients and must not import backend implementation code.

| Directory    | Audience      | Planned stack                       |
| ------------ | ------------- | ----------------------------------- |
| `mobile/`    | MSME owners   | Flutter, Dart, Riverpod, Dio        |
| `dashboard/` | Loan officers | Next.js, TypeScript, TanStack Query |

Keep app-specific dependencies and tests inside each app. Shared design tokens or
generated API clients may later live in a named package under `packages/`; do not
create a shared package for code used by only one app.
