# Brigade

Demand-driven staff scheduling for restaurants: site analytics → staffing needs per shift → a weekly schedule optimised with OR-Tools, respecting availability and preferences.

Built slice by slice to learn FastAPI and Expo / React Native end to end.

```
Expo (worker)     ──┐
                    ├── @brigade/api-client (generated from OpenAPI) ──► FastAPI ──► SQLite
Next.js (manager) ──┘                                                      └──► OR-Tools CP-SAT
```

- Product: [`docs/product.md`](docs/product.md)
- Rules for agents: [`AGENTS.md`](AGENTS.md) and [`.claude/rules/`](.claude/rules)
