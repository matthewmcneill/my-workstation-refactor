---
name: web-accessibility
description: Best practices and guidelines for WCAG 2.1 AA compliance, accessible web components, ARIA attributes, semantic HTML, and keyboard navigation.
---

# Web Accessibility (a11y) Skill

This skill provides standards and checklist guidelines to ensure web applications conform with **WCAG 2.1 Level AA** accessibility standards.

## Core Checklist

### 1. Semantic HTML & Structure
- Use appropriate semantic elements (`<header>`, `<nav>`, `<main>`, `<article>`, `<section>`, `<footer>`).
- Ensure a single `<h1>` tag per page with logical heading hierarchy (`<h1>` -> `<h2>` -> `<h3>`).
- Wrap list items inside `<ul>`, `<ol>`, or `<dl>`.

### 2. Form Controls & Inputs
- Every form input must have an associated `<label>` element with matching `for` / `id` attributes or `aria-label`.
- Display inline error messages connected via `aria-describedby`.
- Mark required fields clearly both visually and programmatically (`aria-required="true"`).

### 3. Keyboard Navigation & Focus
- All interactive elements (`<button>`, `<a>`, `<input>`) must be reachable using the `Tab` key.
- Maintain a highly visible focus indicator on active elements (`:focus-visible`).
- Support modal dialog focus trapping (`Tab` cycles inside open modal; `Escape` closes modal).

### 4. Color & Contrast
- Maintain a minimum contrast ratio of **4.5:1** for normal text and **3:1** for large text (WCAG AA).
- Do not rely solely on color to convey meaning (combine color with text or icons).

### 5. Images & Media
- Include meaningful `alt` attribute text for non-decorative images.
- Use `alt=""` or `aria-hidden="true"` for purely decorative icons.
