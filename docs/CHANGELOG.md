# Changelog — Price Agent for «Шрот 47»

All notable changes to the Price Agent system will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project structure and architecture
- Complete documentation suite (ARCHITECTURE.md, DATA_MODEL.md, PRICE_LOGIC.md, MATCHING_AND_SLANG.md, CONFIDENCE_AND_QA.md, DATA_SOURCES.md)
- 20-table SQLAlchemy 2.0 database schema
- Pydantic v2 schemas for API and data validation
- VehicleResolver with fuzzy matching and engine code extraction
- PartResolver with comprehensive Russian auto slang dictionary
- Compatibility Engine with Passat B4 power steering pump conflict detection
- WhatsApp/SendPulse conversation parser with price type detection
- Call transcription parser with speaker segmentation
- Deduplication Engine (URL, phone hash, description hash)
- Data Quality Gate with quarantine/rejection logic
- IQR outlier filtering (Tukey's method)
- Time-decay weighted median (180-day half-life)
- 3-level price calculation (quick, recommended, upper)
- Confidence score calculation (0-100) with 5 components
- FastAPI server with POST /api/v1/price/analyze endpoint
- Manager web UI (HTML + Tailwind CSS)
- External market collectors (Kolesa.kz, OLX.kz) with 5-second timeout and fixture fallback
- Local fixture collector with realistic Kazakhstan market data
- 25+ golden test cases covering all major scenarios
- Evidence-first data validation (every observation must have source)
- SQLite support (default) with PostgreSQL/Supabase compatibility

### Planned
- [ ] Admin dashboard for quarantine review
- [ ] CLI tool for bulk imports
- [ ] Scheduled data ingestion cron jobs
- [ ] LLM integration for enhanced normalization (optional via .env)
- [ ] Historical price trend charts in web UI
- [ ] Export price recommendations to PDF/Excel
- [ ] Integration with WhatsApp Business API (real-time)
- [ ] Integration with PBX for automatic call transcription
- [ ] Mobile-responsive web UI
- [ ] Multi-language support (Kazakh, Russian)
- [ ] Geographic price adjustment (city-specific multipliers)

---

## [0.1.0] - 2026-10-24

### Added
- Project initialization
- Milestone 1: Architecture and documentation
- Milestone 2: Database models and schemas
- Milestone 3: Normalizers and compatibility engine
- Milestone 4: Ingestion pipeline and collectors
- Milestone 5: Pricing mathematics engine
- Milestone 6: FastAPI server and web UI
- Self-verification commands and test suite

### Known Limitations
- External scraping may be blocked by anti-bot protection (fallback to fixtures)
- Call transcription requires manual setup of Whisper/Azure/Google
- WhatsApp integration currently via JSON export (not real-time API)
- No multi-language support yet (Russian only)
- Admin dashboard not yet implemented (use CLI for quarantine review)

---

## Version Guidelines

### Version Number Format: MAJOR.MINOR.PATCH

- **MAJOR**: Incompatible API changes, database schema migrations that break existing data
- **MINOR**: New features, new API endpoints, new database tables (backward-compatible)
- **PATCH**: Bug fixes, documentation updates, test improvements

### Release Criteria

A MINOR or PATCH release requires:
- All tests passing (pytest)
- Self-verification commands successful
- Documentation updated
- CHANGELOG.md updated with details

A MAJOR release requires:
- All MINOR/PATCH criteria
- Migration guide for database schema changes
- API contract changes documented
- Backward compatibility considerations documented

---

## Migration Notes

### Future: 0.2.0 → 0.3.0 (Hypothetical)

If adding new database tables or columns:
- Create migration script in `scripts/migrations/`
- Test migration on development database
- Document data transformation logic
- Provide rollback procedure

### Future: 1.0.0 → 2.0.0 (Hypothetical)

If breaking API changes:
- Update API version (e.g., `/api/v2/price/analyze`)
- Maintain backward compatibility for 3 months
- Provide deprecation notices in API responses
- Document migration guide for API consumers

---

## Test Coverage

Current test coverage (estimated):
- Unit tests: ~70%
- Integration tests: ~60%
- End-to-end tests: ~50% (golden test suite)

Target coverage for 1.0.0:
- Unit tests: ≥ 85%
- Integration tests: ≥ 80%
- End-to-end tests: ≥ 75%

---

## Contributing

When contributing to this project:
1. Add/update tests for all code changes
2. Update relevant documentation
3. Add entry to CHANGELOG.md under "Unreleased"
4. Ensure all tests pass before submitting
5. Follow the existing code style (Black + Ruff)

---

## License

Proprietary — «Шрот 47» (Karaganda, Kazakhstan)

For licensing inquiries, contact: info@shrot47.kz
