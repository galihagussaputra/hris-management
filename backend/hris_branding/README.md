# hris_branding

First-party Django app for HRIS Management.

## Purpose

Provide one authoritative company branding configuration and service for the web app and API:

- application/company names;
- logo, favicon and Apple touch icon variants with cache-busting versions;
- generated 16/32/48 PNG favicon sizes and ICO output;
- safe ICO/PNG/SVG upload validation and SVG sanitization;
- dynamic `theme-color` using existing `horilla_theme` palettes;
- preview, reset-to-default and admin UI under **Settings → Company Branding**;
- one context processor/template include, replacing duplicated upstream favicon markup.

## Status

Phase 1 skeleton only. Models, services, admin, templates and tests are Phase 2 work. Do not claim branding features are complete until their tests are recorded in `docs/testing/test-results.md`.

## Boundaries

This app must not duplicate `base.Company` or `horilla_theme.CompanyTheme`; it links to them. Upstream migrations and model files are never edited.
