# Sample requests (curl / Postman)

Start the server first: `python manage.py runserver`
In Postman: set the method and URL, then Body → raw → JSON, and paste the JSON.
Run them in order, since the issues need reporter 1 to exist.

## Successes

**1. Create a reporter → 201**
```bash
curl -X POST http://127.0.0.1:8000/api/reporters/ -H "Content-Type: application/json" \
  -d '{"id": 1, "name": "Asha Rao", "email": "asha@example.com", "team": "backend"}'
```

**2. Get all reporters → 200**
```bash
curl http://127.0.0.1:8000/api/reporters/
```

**3. Get one reporter → 200**
```bash
curl "http://127.0.0.1:8000/api/reporters/?id=1"
```

**4. Create a critical issue → 201, message starts with [URGENT]**
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" \
  -d '{"id": 1, "title": "Login button not working on mobile", "description": "Users on iOS 17 cannot tap the login button", "status": "open", "priority": "critical", "reporter_id": 1}'
```

**5. Create a low priority issue → 201, message says "low priority, handle when free"**
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" \
  -d '{"id": 2, "title": "Typo on About page", "description": "Teh -> The", "status": "resolved", "priority": "low", "reporter_id": 1}'
```

**6. Create a high priority issue → 201, message is "Checkout is slow [high]"**
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" \
  -d '{"id": 3, "title": "Checkout is slow", "description": "Takes 8s to load", "status": "in_progress", "priority": "high", "reporter_id": 1}'
```

**7. Get all issues → 200**
```bash
curl http://127.0.0.1:8000/api/issues/
```

**8. Get one issue → 200**
```bash
curl "http://127.0.0.1:8000/api/issues/?id=1"
```

**9. Filter issues by status → 200 (only issue 1)**
```bash
curl "http://127.0.0.1:8000/api/issues/?status=open"
```

## Failures

**10. Empty title → 400 `{"error": "Title cannot be empty"}`**
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" \
  -d '{"id": 10, "title": "", "description": "x", "status": "open", "priority": "low", "reporter_id": 1}'
```

**11. Issue not found → 404 `{"error": "Issue not found"}`**
```bash
curl "http://127.0.0.1:8000/api/issues/?id=99"
```

**12. Reporter not found → 404 `{"error": "Reporter not found"}`**
```bash
curl "http://127.0.0.1:8000/api/reporters/?id=99"
```

**13. Bad email → 400 `{"error": "Invalid email"}`**
```bash
curl -X POST http://127.0.0.1:8000/api/reporters/ -H "Content-Type: application/json" \
  -d '{"id": 2, "name": "Ben", "email": "ben.example.com", "team": "frontend"}'
```

**14. Invalid status → 400**
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" \
  -d '{"id": 11, "title": "x", "description": "x", "status": "done", "priority": "low", "reporter_id": 1}'
```

**15. Reporter that doesn't exist → 400 `{"error": "Reporter with id 42 does not exist"}`**
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" \
  -d '{"id": 12, "title": "x", "description": "x", "status": "open", "priority": "low", "reporter_id": 42}'
```

**16. Duplicate id → 400 `{"error": "Issue with id 1 already exists"}`** (run after #4)
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" \
  -d '{"id": 1, "title": "Again", "description": "x", "status": "open", "priority": "low", "reporter_id": 1}'
```

**17. Broken JSON → 400 `{"error": "Invalid JSON body"}`**
```bash
curl -X POST http://127.0.0.1:8000/api/issues/ -H "Content-Type: application/json" -d '{oops'
```

To start over with empty data, put `[]` back into `issues.json` and `reporters.json`.
