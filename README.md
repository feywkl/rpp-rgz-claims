# РГЗ Вариант 5 Волков Квашнина

![pipeline](https://github.com/feywkl/rpp-rgz-claims/actions/workflows/pipeline.yml/badge.svg)

## Запуск

```
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/health
```

## Тесты

```
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
pytest
```
