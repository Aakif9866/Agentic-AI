# 16-cost-and-token-management — code snippets

## 4. Watch usage

```python
u = resp.usage
print(u.input_tokens, u.output_tokens,
      u.cache_creation_input_tokens, u.cache_read_input_tokens)
```

## 6. The project: Cost Calculator

```bash
# once per computer: install uv (see ch 06 README §9 for Windows)
curl -LsSf https://astral.sh/uv/install.sh | sh

cd 16-cost-and-token-management/cost-calculator
uv sync                                  # installs streamlit only
```

