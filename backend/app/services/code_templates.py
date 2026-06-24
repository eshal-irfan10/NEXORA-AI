"""Full code templates when no LLM API is available."""

import re

_CODE_INTENT = re.compile(
    r"\b(build|write|create|code|program|script|implement|develop|make a|make an|show me|example|sample)\b",
    re.I,
)

TEMPLATES: list[tuple[str, str]] = [
    (r"\b(react|todo|component)\b", """### React Todo App

```tsx
'use client'
import { useState } from 'react'

export default function TodoApp() {
  const [todos, setTodos] = useState<string[]>([])
  const [input, setInput] = useState('')

  const add = () => {
    if (!input.trim()) return
    setTodos((t) => [...t, input.trim()])
    setInput('')
  }

  const remove = (i: number) => setTodos((t) => t.filter((_, idx) => idx !== i))

  return (
    <div className="mx-auto max-w-md p-6">
      <h1 className="text-2xl font-bold mb-4">Todo App</h1>
      <div className="flex gap-2 mb-4">
        <input
          className="flex-1 border rounded-lg px-3 py-2"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && add()}
          placeholder="New task..."
        />
        <button className="bg-blue-600 text-white px-4 py-2 rounded-lg" onClick={add}>Add</button>
      </div>
      <ul className="space-y-2">
        {todos.map((todo, i) => (
          <li key={i} className="flex justify-between border rounded-lg px-3 py-2">
            <span>{todo}</span>
            <button className="text-red-500" onClick={() => remove(i)}>Delete</button>
          </li>
        ))}
      </ul>
    </div>
  )
}
```

Run: `npx create-next-app@latest my-todo --typescript` then paste this in `app/page.tsx`."""),

    (r"\b(fastapi|api|backend)\b", """### FastAPI REST API

```python
# main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="My API")

class Item(BaseModel):
    name: str
    price: float

items: list[Item] = []

@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/items")
def list_items():
    return items

@app.post("/items")
def create_item(item: Item):
    items.append(item)
    return item

@app.delete("/items/{index}")
def delete_item(index: int):
    if index < 0 or index >= len(items):
        raise HTTPException(404, "Not found")
    return items.pop(index)
```

```bash
pip install fastapi uvicorn
uvicorn main:app --reload
```
Open: http://localhost:8000/docs"""),

    (r"\b(pandas|csv|data\s*analysis|eda)\b", """### Pandas Data Analysis

```python
import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv("data.csv")

# Quick overview
print(df.shape)
print(df.dtypes)
print(df.describe())
print(df.isnull().sum())

# Clean missing values
df = df.dropna()  # or df.fillna(df.mean(numeric_only=True))

# Analysis
summary = df.groupby("category")["sales"].agg(["mean", "sum", "count"])
print(summary)

# Plot
df["sales"].hist(bins=20)
plt.title("Sales Distribution")
plt.savefig("sales_hist.png")
plt.show()
```"""),

    (r"\b(python|hello|calculator|program)\b", """### Python Program Example

```python
def calculator():
    print("Simple Calculator")
    print("1. Add  2. Subtract  3. Multiply  4. Divide")
    choice = input("Choice (1-4): ")
    a = float(input("First number: "))
    b = float(input("Second number: "))

    ops = {
        "1": ("+", lambda x, y: x + y),
        "2": ("-", lambda x, y: x - y),
        "3": ("*", lambda x, y: x * y),
        "4": ("/", lambda x, y: x / y if y else "Cannot divide by zero"),
    }
    sym, fn = ops.get(choice, ("?", lambda x, y: "Invalid"))
    result = fn(a, b)
    print(f"Result: {a} {sym} {b} = {result}")

if __name__ == "__main__":
    calculator()
```

Run: `python calculator.py`"""),

    (r"\b(html|website|web\s*page)\b", """### HTML + CSS Web Page

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>My Website</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { font-family: system-ui, sans-serif; background: linear-gradient(135deg, #667eea, #764ba2); min-height: 100vh; }
    .hero { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 100vh; color: white; text-align: center; padding: 2rem; }
    h1 { font-size: 3rem; margin-bottom: 1rem; }
    button { background: white; color: #667eea; border: none; padding: 12px 32px; border-radius: 999px; font-size: 1rem; cursor: pointer; margin-top: 1rem; }
  </style>
</head>
<body>
  <section class="hero">
    <h1>Welcome to My Site</h1>
    <p>Built with HTML & CSS</p>
    <button onclick="alert('Hello!')">Get Started</button>
  </section>
</body>
</html>
```

Save as `index.html` and open in browser."""),

    (r"\b(javascript|js|node)\b", """### JavaScript Node.js API

```javascript
// server.js
const http = require('http');

const server = http.createServer((req, res) => {
  if (req.url === '/' && req.method === 'GET') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ message: 'Hello from Node.js!' }));
  } else if (req.url === '/users' && req.method === 'GET') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify([{ id: 1, name: 'Ali' }, { id: 2, name: 'Sara' }]));
  } else {
    res.writeHead(404);
    res.end('Not Found');
  }
});

server.listen(3000, () => console.log('Server running on http://localhost:3000'));
```

Run: `node server.js`"""),
]


def wants_code(message: str) -> bool:
    return bool(_CODE_INTENT.search(message))


def match_code_template(message: str) -> str | None:
    msg = message.lower()
    for pattern, template in TEMPLATES:
        if re.search(pattern, msg, re.I):
            return template
    if wants_code(msg):
        return (
            "### Code Help\n\n"
            "I can generate full code! Try being more specific, for example:\n"
            "- `Build a React todo app`\n"
            "- `Write a FastAPI REST API`\n"
            "- `Pandas CSV analysis code`\n"
            "- `Python calculator program`\n"
            "- `HTML landing page`\n\n"
            "**Tip:** Add a free **Groq API key** in `backend/.env` for unlimited smart AI code generation:\n"
            "Get key: https://console.groq.com → `GROQ_API_KEY=gsk_...`"
        )
    return None
