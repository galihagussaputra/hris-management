.PHONY: dev prod down logs check migrations test mobile-check provenance

COMPOSE := docker compose
PROD_COMPOSE := $(COMPOSE) -f docker-compose.yml -f docker-compose.prod.yml

dev:
	$(COMPOSE) up --build

prod:
	$(PROD_COMPOSE) up -d --build

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f web scheduler

check:
	cd backend && python manage.py check && python manage.py makemigrations --check --dry-run

test:
	cd backend && python manage.py test

mobile-check:
	cd mobile/horilla_mobile && flutter pub get && dart format --output=none --set-exit-if-changed lib test tool && flutter analyze && flutter test

provenance:
	@cat UPSTREAM.md
