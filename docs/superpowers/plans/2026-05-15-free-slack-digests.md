# Free Slack Digests Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a free GitHub Actions based Slack digest runner for weather project news, AI engineering YouTube links, and project ideas.

**Architecture:** A Python standard-library package reads JSON configuration, fetches RSS/XML sources, scores and formats items, and posts to Slack webhooks. GitHub Actions runs it daily at 06:00 UTC, which is 09:00 MSK.

**Tech Stack:** Python 3.11, unittest, urllib, xml.etree.ElementTree, GitHub Actions, Slack Incoming Webhooks.

---

### Task 1: Tests

**Files:**
- Create: `tests/test_digests.py`

- [x] Write tests for RSS parsing, keyword scoring, Slack-safe formatting, and idea rotation.
- [x] Run tests and verify they fail before implementation.

### Task 2: Digest Engine

**Files:**
- Create: `src/digests.py`
- Create: `src/__init__.py`

- [x] Implement RSS parsing, filtering, scoring, message building, and webhook posting.
- [x] Keep implementation dependency-free so GitHub Actions does not need package installs.

### Task 3: Configuration

**Files:**
- Create: `config/weather_sources.json`
- Create: `config/youtube_sources.json`
- Create: `config/ideas.json`
- Create: `project_notes/weather_project.md`

- [x] Add editable source lists and project context.

### Task 4: Cloud Schedule

**Files:**
- Create: `.github/workflows/daily-digests.yml`

- [x] Add daily schedule and manual dispatch.
- [x] Run all three digest modes with separate Slack webhook secrets.

### Task 5: Documentation

**Files:**
- Create: `README.md`

- [x] Explain Slack webhook setup, GitHub secrets, local dry run, and deployment.
