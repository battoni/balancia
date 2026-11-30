# State: Reforma hub as a white-label platform for accounting firms
Stage: delivered — PR #5
Updated: 14/11/2026
Branch: feature/rnc-4-white-label-platform · Worktree: .claude/worktrees/rnc-4
## Done
Intent approved 13/11 (delegated) · spec closed 13/11 (40 R · 49 A · 31 D, owner decisions O1–O12) ·
plan approved 13/11 (delegated): F1a F1b F2a F2b F2c F3a F3b F3c F4a F4b F6a F6b F5a F5b F4c F4d F7
(+ optional F9a F9b), then verify. Baseline suites: 1851 Pest · 1289 Vitest · 180 Playwright.
- **F1a Firm by host — API** (A1–A5; AM1, AM2, AM4 API half, AM8, AM9) · 13/11 · full Pest 1917
  (+66: `FirmByHostTest`, `FirmMismatchTest`, `PlatformSeedersTest`, `LoginFirmTest`,
  `UsersFirmScopeTest`, `RegistrationClosedTest`, `StatefulHostTest`), all green; Vitest and
  Playwright not run (no app.balancia change; F1b runs both in full, AM5) · Pint, PHPStan, mirror check
  green · pre-commit green 13/11/2026 (arcus review inline: constants extracted, docs bumped).
  Red first: 56 of the 66 new tests failed before the code (A1 and the own-host cases already held).
  Mutations seen red: platform firm by header (AM9), firm-less non-operator at root, mismatch check
  removed (D5). Not caught: `UserService::delete`'s own firm guard (the controller's scoped `find`
  404s first — defence in depth).
  P6 security list (for verify): firm chosen in `ResolveCurrentFirm` (session firm / platform firm
  / header via `FirmResolver::findTenantBySlug`) and `QaLoginAsController::requestedFirm` (header,
  else Host); login refused in `AuthService::authenticate`, `LoginCodeService::findAccount`,
  `QaLoginAsController` (all `FirmResolver::belongsTo`); user reads scoped in `UserRepository`.
  Existing tests changed for D5 (header now 403, not ignored): `FirmScopeTest`, `PortalMeTest`,
  `PortalReferralsTest`, `LedgerTest`; `SeedShapeTest` (hub follows franco); registration tests run
  under `registration.enabled`; Auth unit tests get `CurrentFirm`/`FirmResolver`.
- **F1b Firm by host — SPA and local hosts** (A6, A7; AM3, AM4 SPA half, AM5) · 13/11 · full Vitest
  1311 (+22: `firmHost.helper.spec`, `FirmNotFoundView.view.spec`, and new cases in `provider.spec`,
  `errorHandler.helper.spec`, `TheRouteGuard.spec`, `usePublicFirm.spec`, `useTracking.spec`) · full
  Playwright 183 (+3: `e2e/tenancy/firm-host.spec.ts`) · full Pest 1917 (no API change) · all green ·
  vue-tsc, aliases, ESLint, Prettier, Pint, PHPStan, mirror check green · pre-commit green 13/11/2026
  (vue + design reviews inline, nothing to fix).
  Red first: all 11 new Vitest cases and the 2 new spec files failed before the code. Mutations seen
  red (all 3 e2e): `X-Firm` dropped from the provider, the mismatch branch removed from
  `errorHandler`, the not-found swap disabled in `TheRouteGuard`.
  What changed: `firmHost.helper` (`firmSlugFromHost`, `currentFirmSlug`, `rootSiteUrl`); the provider
  sets `X-Firm` after a service's own headers; `API_URL` defaults to `/api`, `ROOT_DOMAIN` new;
  `errorHandler` treats 403 `firms.mismatch` like a 401; `usePublicFirm().isFirmMissing`;
  `TheRouteGuard` asks the firm once on a firm host and renders `FirmNotFoundView` (pt-BR "Escritório
  não encontrado", link to the root) in place of any path; Vite `server`/test/`preview` proxy `/api`
  (keeps Host, `VITE_API_PROXY_TARGET` overrides the target) and `allowedHosts: ['.localhost']`;
  Playwright `baseURL` `http://franco.localhost:<port>` (D31); `.env.example`, `.env.test` (retired
  comment, AM4) and this worktree's `app.balancia/.env` carry `VITE_API_URL=/api`, `VITE_ROOT_DOMAIN`.
  Existing e2e touched: `fixtures/auth.ts` answers `public/firm` by default (W13). Every e2e intercept
  already matched `**/…` on any host.
  Live (AM3, through Vite's proxy, fresh seed): `public/firm` on `alvorada.localhost:5173` names
  Alvorada; `patricia` 422 on alvorada, 200 on franco (`auth/me` 200 on the session); patricia's
  pipeline 40 leads, `helena.alvorada`'s 0; franco session + `X-Firm: alvorada` 403 `firms.mismatch`;
  `xyz.localhost` 404 `firms.notFound`; root → `hub`; the session cookie is host-only (no Domain).
- **F2a Firm brand, product name, mail brand, consent versions — API** (A8–A10; R8, R9, R12, R13) ·
  14/11 · full Pest 1932 (+15: `Firm/PublicFirmBrandTest` 6, `Mail/FirmMailBrandTest` 3,
  `Lead/ConsentVersionTest` 6), all green; Vitest and Playwright not run (no app.balancia change) · Pint,
  PHPStan, mirror check green · pre-commit green 14/11/2026 (arcus review inline: the seeded consent
  default made write-once, unused update methods dropped, `based-on` bumped). `make fresh-seed` clean.
  Red first: all 15 new tests failed before the code. Mutations seen red: `platform` dropped from
  `PublicFirmResource`, the firm logo shown under a sub-brand, `auth/me` without `withPlatform`, the
  sender back on the firm's mailbox, the band not the firm's primary, links at the root, a new
  consent text rewriting v1, the sub-brand's name not filled, v1 not copied from the platform default.
  What changed: `firms` + `short_name`, `tagline`, `proof`, `logo_path`, `modules` (json, model
  default `[]`); `PublicFirmResource` + `logo_url`, `is_platform`, `platform.name`; `auth/me` +
  `platform.name` (`UserResource::withPlatform`); `Firm/Services/MailBrand` (name, ink = primary,
  accent, logo, mailbox, the firm's own site) carried in `MeetingMailDTO`, `ReferralMailDTO`,
  `BriefingMailDTO` and read by the `mail.*` composer; every mail is from `mail.from.address` under
  the firm's name, reply-to its mailbox (D11); `config('balancia.brand')` removed; `MailPreviewController`
  takes `?firma=<slug>`. Consent: `platform_settings` + `PlatformSettings` (`consent_default`,
  write-once seed), `firm_consent_versions` + `FirmConsentVersion` + `ConsentTextService` (current,
  `startFirm`, `createVersion`, `forLead`, `contractConsent`); `ConsentTerms` keeps `VIA_*`, the
  generic `CONTRACT_TEXT`, `PLACEHOLDER`, `fill()`. Seeds: Franco short name + the landing's proof +
  v1 (C5); hub short name + default + v1; alvorada short name, tagline, proof + v1.
  Existing tests changed: `PublicFirmTest` (exact JSON), `PublicBrandTest` (main brand's own proof),
  `PublicDiagnosticsTest` and `BrandLeadTest` (Franco's v1 words, C5; sender `mail.from.address`,
  reply-to the mailbox), `ReferralsTest` (a literal stored text), `ContractReferralTest` and
  `RadarBatchReferralTest` (generic contract text filled), `PublicBookingTest` and
  `DailyBriefingCommandTest` (links on `franco.localhost`, C6), `PlatformSeedersTest` (seeders called
  through the container), `BriefingMailActionTest` (DTO's brand). `MailSenderTest` unchanged: it
  reads `.env`, and D11 keeps `MAIL_FROM_ADDRESS` as the sender.
- **F2b Runtime brand in both layouts — SPA** (A11, A12; R9, R10, R11) · 14/11 · full Vitest 1327
  (+16: `composables/brand/useFirmBrand.spec` 5, `useBrandTheme.spec` 7, `MNavbarBrand.spec` 2,
  `brandPalette.spec` +2 brands (franco, alvorada) and the 400 on the dark grounds; file moved) · Playwright: new
  `e2e/brand/two-palettes.spec.ts` 17 (2 firms × 2 schemes × landing/diagnostic/home/pipeline + the
  rail's names and title) and the touched `site/brands.spec.ts` 11, plus the adjacent folders theme,
  site, tenancy, diagnostic, navigation, pipeline, users, auth — 141, all green · Pest not run (no API
  change) · vue-tsc, aliases, ESLint, Prettier, sanitize, Pint, PHPStan, mirror check green ·
  pre-commit green 14/11/2026 without the full Playwright suite (F2c1 runs it; vue + design reviews
  inline: nothing left to fix).
  Red first: all 12 new composable cases and both `MNavbarBrand` cases failed before the code (modules
  absent); the new 400 assertions failed for express, prime, murky and franco on the old 400 (4.29:1 on Franco's row, dark canvas).
  Mutations seen red: the stored firm not read at boot (2 specs), the sub-brand painted with no public
  layout up, the rail block rendered before a firm is known, `useBrandTheme()` dropped from `App.vue`
  (4 e2e).
  What changed: `src/composables/brand/` — `useFirmBrand` (one `public/firm` per page load, no
  `X-Brand`, kept in `sessionStorage` `app.balancia:firm-brand` and read at boot; `isFirmMissing` moved here
  from `usePublicFirm`), `useBrandTheme` (mounted by `App.vue`: the firm's ramp on `<html>` for both
  layouts, `platform.name` as `document.title` off public pages) + `useSubBrandTheme` (`ThePublicLayout`:
  a sub-brand over the firm's only while a public layout is up), moved `brandPalette`, `publicBrand`, the
  `BRAND_*` constants; `PublicFirm` moved to `@Interfaces` (+ `is_platform`, `logo_url`, `platform`).
  The Site module re-exports all of it; `usePublicFirm` takes the main brand from `useFirmBrand` (one
  request, not two). `TheRouteGuard` reads `useFirmBrand`. `MNavbarBrand` (new molecule) in the rail and
  the drawer: firm tile + logo text + `platform.name`. `ThePublicLayout`'s mark writes the firm's
  `logo_text`. `hub.css` neutral slate theme (franco.css's shape), `VITE_ACTIVE_THEME` default `hub`
  (`vite.config.ts`, `theme.constant.ts`, `.env.example`, `.env.test` with its retired comment, this
  worktree's `app.balancia/.env`); `index.html` title "Carregando…". `brandPalette`'s 400 is lightened to
  read on the dark canvas/panel (C7).
  Existing tests changed: `TheRouteGuard.spec` (mocks `@Composables`' `useFirmBrand`), the two navbar
  organism specs (stub `MNavbarBrand`), `site/brands.spec.ts` (the host firm's header-less boot read is
  allowed beside the brand's; back on the main brand the root wears Franco's row, `data-brand=franco`).
- **F2c1 Scripted rename — role slug, routes, workspace and locale keys** (A13, A14; R14; AM6) · 14/11 ·
  scripted with `perl -pi` over `git ls-files api.balancia app.balancia` (CHANGELOGs excluded), tests first then
  code; per-pattern file counts in the commit body. Role `ceo` → `gestao` (seeders, Briefing's recipients,
  the bell's team roles, every test); `/reinaldo/*` → `/gestao/*`, `/ceo/*` → `/management/*`, route
  names `ceo-*` → `management-*`, `WORKSPACES`/rail/channel key `ceo` → `management`, locale keys
  `navigation.management` / `home.workspaces.management`; e-mail and briefing links → `/gestao`. New tests:
  `SeededRolesTest` "no `ceo` role" (A14), Workspace `routes.spec` 4 × "matches no route" for `/reinaldo`,
  `/ceo` and their briefing (A13). 14 units minor-bumped with a CHANGELOG line. **FULL GATE**: 1933 Pest ·
  1331 Vitest · 200 Playwright (4 flaky on the 1.1 h loaded run — diagnostic, navigation, site, users —
  green when re-run alone) · pint, PHPStan, vue-tsc, aliases, mirror check, lint/format/sort-locales ·
  convention reviews done inline (mechanical diff, no finding) · pre-commit green 14/11/2026.
- **F2c2 Franco/Reinaldo strings → the host firm; names guards** (A13, A15, A16; R14, R15; AM6) · 14/11 ·
  **FULL GATE**: 1938 Pest · 1345 Vitest · 204 Playwright (no flaky on the 4.1 min run; `site.spec` and `portal/access.spec` updated for the firm's `proof` and "Gestão", then re-run green) · pint, PHPStan, vue-tsc, aliases,
  ESLint, Prettier, sort-locales, mirror check green · convention reviews inline (vue, design, arcus):
  nothing left to fix · pre-commit green 14/11/2026.
  Red first: `NoTenantNamesTest` (the `nfe:import` help named `franco`), `SeededRolesTest` "Gestão",
  `noTenantNames.spec` (108 locale strings, `ALogo`'s default, `PROOF_POINTS`' "RNC"), `firmNames.spec`,
  the navItems "Gestão" case, `ALogo` "draws nothing", `MFirmLogo.spec` (absent), the `useBrandTheme`
  names case; `no-franco.spec.ts` 3 of 4 red against the old locales. Mutations seen red: `setFirmNames`
  dropped from `useBrandTheme`, `BRAND_QUERY.main` back to `franco`.
  What changed: locale values scripted (`locales.py` over `local/*.json`: 56 pt-BR, 54 en) —
  "Franco Contabilidade" → `{firmName}`, "Franco" → `{firmShort}`, "Reinaldo" → "Gestão"/"Management",
  `site.landing.proof.*` removed, `closingText` and `auth.brand.domain` generic. `libraries/i18n`:
  `withFirmPlaceholders` turns `{firmShort}`/`{firmName}` into linked messages `@:{'firm.short'}` /
  `@:{'firm.name'}` (braced: the bare form eats a following comma), `setFirmNames` (empty until a firm
  answers); `useBrandTheme` calls it with `short_name || name`. `ALogo` has no default name (draws
  nothing); new `MFirmLogo` (host firm's `logo_text`) on sign-in, forgot password, terms, not found,
  firm not found, repricing letter. Landing proof strip = firm's `proof` only (C10). `?marca=principal`
  or the host slug is the main brand (C9). API: `RoleSeeder` "Gestão" + generic descriptions,
  `nfe:import` help example `alvorada`; `phpunit.xml` gains the `Arch` suite. Units bumped: ALogo 3.0.0,
  MFirmLogo 1.0.0, composables, locales, Site, Repricing, Auth layouts/Terms/ForgotPassword, NotFound,
  FirmNotFound, e2e, database.
  Known gap recorded (Site RULES): the footer's credentials line is Franco's certifications.
- **F3a Modules per firm — API with degrade** (A17–A21; R16–R20) · 14/11 · full Pest 1985 (+47:
  `Unit/Modules/Firm/FirmModulesServiceTest` 13, `Firm/ModuleGateTest` 16, `Firm/ModuleCommandsTest` 4,
  `Briefing/BriefingDegradeTest` 4, `Portfolio/ContractDegradeTest` 3, `Radar/RadarDegradeTest` 4,
  `Auth/MeFirmTest` 3), all green · full Vitest 1345 (`--maxWorkers=2`; no app.balancia change) · Playwright
  not run (no app.balancia change, no e2e file added or edited — phase gate) · Pint, PHPStan, aliases,
  vue-tsc, ESLint, Prettier, sort-locales, mirror check, `wt-test` green; check-portal and check-cortex
  skip themselves here · arcus review inline (unit versions bumped, `based-on` with them on the
  balancia-origin units; nothing else to fix) · pre-commit green 14/11/2026 without the full Playwright
  suite. `make fresh-seed` clean: franco every key, alvorada every opt-in but `brands`, hub none.
  Red first: 41 of the 47 failed before the code (the six "while it is on" sanity cases passed).
  Mutations seen red (14, one per rule): `GET partners` ungated, `briefing:send` and
  `assistant:notify-expiring` walking every firm, the briefing's referrals and Radar action read
  regardless, the dependency check and the operator check on `channel` removed, the contract alert's
  referral fields kept, the Radar reading XMLs without `fiscal` and partners without `partners`, the
  chat start allowed, `X-Brand` read with `brands` off, `auth/me` without `firm`, the e-mail's
  referral block unguarded.
  What changed: Firm — `Helpers/FirmModules` (`CORE`, `OPT_IN`, `OPERATOR_ONLY`, `ALL`, `DEPENDENCIES`,
  `DISABLED`), `Services/FirmModulesService` (only writer; unknown 422, dependency 422, `channel` 403 for
  a non-operator), `CurrentFirm::hasModule()` / `forEachFirmWithModule()`,
  `FirmRepository::updateFirmModules()`, `Resources/FirmSummaryResource`; `app/Http/Middleware/
  EnsureModuleEnabled` (alias `module`, 404 `modules.disabled`, last on the route) on 60 routes of
  `api.local.php` (partners, portal, ledger, referrals, lead partner-matches/referrals → `partners`;
  repricing, client import, client timeline → `portfolio`; `fiscal`, `radar`, `contracts`, `assistant`,
  `briefing`, `brands`, `channel`; the Radar batch and the contracts' legal referral need `partners`
  too); `ResolveCurrentBrand` knows no sub-brand with `brands` off (C12); the diagnostic's chat start
  422 `modules.disabled` without `chat`. Degrade: `BriefingService` (`referrals` null, no fee range,
  no SLA/Radar action — C11), the briefing e-mail (no referral block, `preheader_no_referrals`),
  `RadarService` (no XML evidence nor key without `fiscal`, empty partner pickers without `partners`),
  `ContractService`/`ContractAlertResource` (no referral field without `partners`); `briefing:send`,
  `assistant:notify-expiring` skip firms without the module. `auth/me` + `firm` (null firm-less) and
  `platform: {name, is_operator, view_as}`. Seeds: `FirmSeeder` every key, `DemoFirmSeeder` D18's set,
  `PlatformFirmSeeder` none; `FirmFactory` every key (W32). Units bumped: Firm 1.6.0, Auth 2.12.0,
  Briefing 1.5.0, Radar 1.3.0, Portfolio 1.6.0, Diagnostic 1.3.0, Assistant 1.2.0, database 1.25.0,
  mail views 1.3.0. Known gap (Firm RULES): the SPA enforces nothing until F3c — the root's chat is
  refused on `hub`, which has no `chat`.
- **F3b1 `FirmProvisioner` + `firm:create`** (A22; R21, R13; D17; AM7) · 14/11 · full Pest 2002 (+17:
  `Firm/CreateFirmCommandTest` — firm + palette + core/`briefing`, six sector pages in order, consent
  v1 = platform default, `gestao` manager not a specialist, printed 16-char password refused on
  `franco` and signing in on `acme`, `--specialist` hours = business hours, refusals `www`/`hub`/
  `Acme!`/`-acme`/`franco`, taken username, taken/malformed e-mail, no name/manager, rollback), all
  green · full Vitest 1345 (`--maxWorkers=2`; no app.balancia change) · Playwright not run (no app.balancia
  change, no e2e file added or edited — phase gate) · check-app (aliases, vue-tsc), check-api (Pint,
  PHPStan), check-portal and check-cortex (skip themselves here), mirror check, sanitize (ESLint,
  Prettier, sort-locales) green · arcus review inline (units bumped; nothing else to fix) ·
  pre-commit green 14/11/2026 without the full Playwright suite. `make fresh-seed` clean (6 sector
  pages, 5 specialists, 25 hours — as before). Live: `php artisan firm:create acme --name="Acme
  Contábil" --manager=helena.acme --email=…` printed the password; through Vite's proxy on
  `acme.localhost:5173` (API on 8001, Pitfalls) `public/firm` named Acme, the login answered 200 and
  `auth/me` gave `helena.acme`, Gestão, firm `acme`, modules `['briefing']`; `firm:create www` exit 1
  `firms.slugReserved`.
  Red first: all 17 failed before the code (no command). Mutations seen red: the transaction dropped
  (rollback case), the reserved check off, the sector pages skipped, the modules write skipped,
  `--specialist` ignored, consent v1 skipped.
  What changed: Firm — `Services/FirmProvisioner`, `DTOs/CreateFirmDTO`, `DTOs/ProvisionedFirm`,
  `FirmRepository::createFirm()`; `app/Console/Commands/CreateFirm.php`. Content —
  `Helpers/DefaultSectorPages` (the six pages moved out of `SectorPageSeeder`),
  `SectorPageService::startFirm()`, `SectorPageRepository::upsertSectorPage()`. Booking —
  `Services/SpecialistService::makeBookable()`, `SpecialistRepository::upsertSpecialist()` /
  `replaceSpecialistHours()`. Auth — `UserStoreDTO` + `email`, `is_specialist` (no form rule, so the
  form never sends them), `UserService::isEmailAvailable()`, `RoleService::MANAGER_SLUG`. Seeders
  `SectorPageSeeder` and `SpecialistSeeder` now go through those services (rows unchanged). Units
  bumped: Firm 1.7.0, Content 1.1.0, Booking 1.5.0, Auth DTOs 1.5.0, Auth Services 2.8.0, database
  1.26.0.
- **F3b2 Seeders per firm + the demo firm + `gestao.hub`** (A23; R22, R23; D18; AM7, AM3's moved check) ·
  14/11 · full Pest 2009 (+7: `Seed/DemoFirmSeedTest` — the local seed gives Alvorada ≥ 40 leads, ≥ 3
  meetings, referrals naming Alvorada not Franco, traffic, ≥ 200 clients, contracts, NF-e, served notes,
  every row in its own firm, Franco's counts unchanged; Alvorada's four people, two specialists with
  hours, `parceiro.alvorada.<n>` logins; contact data not Franco's, `hub` the one platform firm with no
  module and its `gestao.hub` manager; a module off seeds none of its data; `PlatformManagerSeeder`
  refuses testing/production/staging ×3), all green · full Vitest 1345 (`--maxWorkers=2`; no app.balancia
  change) · Playwright not run (no app.balancia change, no e2e file added or edited — phase gate) ·
  check-app, check-api (Pint, PHPStan), check-portal and check-cortex (skip themselves here), mirror
  check, sanitize green · arcus review inline (database unit 1.27.0 + its rule, Franco-only docblocks
  generalised; nothing else to fix) · pre-commit green 14/11/2026 without the full Playwright suite.
  `make fresh-seed` clean in 14.6 s: franco 40 leads · 14 meetings · 8 partners/12 referrals · 757
  visitors · 500 clients · 40 contracts · 2629 NF-e · 10 notes; alvorada 40 · 14 · 8/12 · 757 · 320 ·
  40 · 2287 · 10, 6 sector pages; hub `gestao.hub` only.
  Red first: all 6 first tests failed before the code (no Alvorada data, no team, no
  `PlatformManagerSeeder`). Mutations seen red: the module gate in `forEachDemoFirm` off (Alvorada got 8
  partners with `modules` empty), `PlatformManagerSeeder`'s `local` gate off (5 red, `SeedShapeTest`'s
  exact list included). The demo data stays out of the Pest seed by construction: only `DemoFirmSeeder`
  (local only) makes Alvorada, and the per-firm seeders seed the firms that exist.
  Live (AM3's moved check, W46): through Vite's proxy on `alvorada.localhost:5173` (API on 8001)
  `public/firm` named Alvorada; a diagnostic start answered `visitante` with "Autorizo Alvorada
  Contabilidade…"; `helena.alvorada` and `equipe.alvorada` saw 41 leads (visitante 6), `patricia` on
  `franco.localhost` 40 (visitante 5) — the new lead in Alvorada's board only; `gestao.hub` signed in at
  `localhost:5173`, Gestão, firm `hub`.
  What changed: `database/seeders/Concerns/SeedsEachDemoFirm` (`forEachDemoFirm` with a module skip and
  the firm's ordinal, `demoFirms`, `teamOf`, `managerOf`); `PipelineSeeder` (team by role, names shifted
  13 for another firm), `PartnerSeeder` (`partners`; message "A <short name> indica…"),
  `PartnerUserSeeder` (`partners`; `parceiro.<slug>.<n>` / `portal.<slug>.<n>@` off Franco),
  `MetricsSeeder`, `ClientSeeder` (`portfolio`; Alvorada 320 from seeds +100), `ContractSeeder`
  (`contracts`), `NfeSeeder` (`fiscal`; one folder and one line per firm), `AssistantNoteSeeder`
  (`assistant`; Franco's usernames → the firm's stand-ins by role); `DemoFirmSeeder` + `equipe.alvorada`,
  `camila.alvorada`, its six sector pages; `SpecialistSeeder` profiles for Alvorada's two; new
  `PlatformManagerSeeder` (local only) in `seeders.local.php`. Database unit 1.27.0.
- **F3c Modules per firm — SPA** (A24, A25; R17, R19, R20) · 14/11 · full Vitest 1391 (`--maxWorkers=2`;
  +46: `User/store.spec` 3, `attachAuthGuard.helper.spec` 4, `navItems.local.spec` 10,
  `libraries/router/routes.local.spec` 20 new, `BriefingView` A25, `RadarView`, `ContractsView`, `LeadView` 2,
  `DiagnosticView.chatOff.spec` 2), all green · full Pest 2011 (+2: `PublicFirmTest` modules, `MeFirmTest`
  sign-in answer), all green · Playwright: the phase's files `tenancy/modules.spec.ts` (new, 4) and
  `diagnostic/chat.spec.ts` (edited) 10/10, plus — because `fixtures/auth.ts` changed — every folder
  whose screens are opt-in (briefing, radar, contracts, navigation, pipeline, portal, channel,
  assistant, fiscal, repricing, brand, tenancy, diagnostic): 113 tests, 112 green and 1 timeout (`diagnostic.spec.ts` quiz walk, a slot button 'not stable' under load) that passed 8/8 when its file ran alone with `--retries=0`; the rest of the suite not run
  (phase gate) · check-app (aliases, vue-tsc), check-api (Pint, PHPStan), mirror check, sanitize
  (ESLint, Prettier, sort-locales) green; check-portal and check-cortex skip themselves here ·
  vue-conventions, design-conventions and arcus reviews inline (computed order in `DiagnosticView`
  fixed; nothing else) · pre-commit green 14/11/2026 without the full Playwright suite.
  Red first: 38 of the new/changed Vitest cases and the 3 new Pest assertions failed before the code
  (the Diagnostic chat specs that only wait for the toggle, and the "while on" cases, passed).
  Mutations seen red: the guard's module check off (3 unit + 3 e2e red), the rail's `onlyEnabled`
  filter off (e2e), the rail's `partners` entries unmarked (2), the Contracts picker asked regardless (1).
  Live (worktree API on 8001, `make fresh-seed`, Alvorada's `partners` off by tinker, then restored):
  `public/firm` with `X-Firm: alvorada` listed `[portfolio, fiscal, radar, contracts, briefing]`;
  `helena.alvorada`'s sign-in answered `firm.modules` the same and `platform`; `GET partners` 404
  `modules.disabled`, `GET leads` 200; the root's `public/firm` `is_platform` true, `modules` []. The rail
  and the not-found screen were proven in Playwright on the mocked session (W52), not in Chrome
  (verify's rounds).
  What changed: SPA — `@Enums` `FIRM_MODULE`; `User` store `firm`/`platform` + `hasModule` (kept when a
  payload has no `firm` key); `attachAuthGuard` `meta.module` → not-found at the same address, after the
  permission, and `meta.moduleFallback` on the redirect it came from; `routes.local.ts` `ofModule()` marks
  Partner/Portal (`partners`), Repricing (`portfolio`), Fiscal, Radar, Contracts, Assistant, Briefing,
  Brands, Channel; Workspace `management-home` falls back to the metrics; `navItems.local.ts` entries carry
  `module`, `onlyEnabled` filters them (TheNavbar untouched); Briefing draws no referral tile/panel when
  `referrals` is null; Radar and Contracts take `canRefer` (no batch / no legal referral, no picker
  request, no "enviados" tile); `LeadView` no `MLeadRouting` without `partners` (W38); the diagnostic's chat
  toggle only with `chat`. API — `PublicFirmResource` `modules`; `AuthController::login` and
  `LoginCodeController::verify` answer `withPlatform()`. Unit versions bumped (User 2.2.0, helpers 1.15.0,
  TheNavbar 1.9.0, Briefing/Radar/Contracts 1.2.0, Pipeline 1.5.0, Diagnostic 1.4.0, Home 3.6.0, e2e 1.19.0,
  api Firm 1.8.0, Auth 2.13.0). Spec C13, C14.
- **F4a Platform operator and console — API** (A26–A28; R11, R24, R25; AM1) · 14/11 · **SECURITY-SENSITIVE:
  flagged for the verify review (P6)** · full Pest 2118 (+107: `Platform/OperatorSignInTest` 7,
  `Platform/PlatformFirmsTest` 22, `Platform/ConsentDefaultTest` 7, `Access/Phase4AccessTest` 51 + the route
  matrix's 7 new rows; `RoleLoginTest` lost its `battoni` row — moved to `OperatorSignInTest` — and `SeedShapeTest`
  expects `battoni` as the one firm-less account), all green · full Vitest 1391 (`--maxWorkers=2`; only
  locale JSON changed in app.balancia) · Playwright not run (no e2e file added or edited — phase gate) · check-app
  (aliases, vue-tsc), check-api (Pint, PHPStan), mirror check, sanitize (ESLint, Prettier, sort-locales)
  green; check-portal and check-cortex skip themselves here · arcus review inline (vue/design reviews not
  applicable: no Vue/TS file changed; nothing to fix) · pre-commit green 14/11/2026 without the full
  Playwright suite.
  Red first: the cross-firm negative tests were written first; 77 of the 87 new tests failed before the code
  (the 3 "unknown id → 404" and the 7 "operator passes" rows held only because the routes did not exist — the
  latter tightened to also refuse 404). Mutations seen red: `platform.operator` dropped from the routes (14 red:
  a firm account with the key, a firm-placed `operador`), `RoleService`'s operator-only guard off (2), the lead
  count scoped by `FirmScope` (1), `provideManager`'s firm check off (1 — another firm's manager reset), the
  `{escritorio}` check off (2).
  Live (worktree API on 8001, `make fresh-seed`, HTTP with a cookie jar, W56): `battoni` at the root → `firm`
  null, `is_operator` true; with `X-Firm: franco` 422; `platform/firms` hub 0 · alvorada 40 · franco 40 leads
  with their modules; `GET leads` as the operator 0 (hub's); `POST platform/firms` ipe → `http://ipe.localhost:5173`
  + `gestao.ipe` and a password; primary `#7fd3ff` 422 `brand.lowContrast`; `gestao.ipe` signed in with
  `X-Firm: ipe` (firm ipe) and got 403 on `platform/firms`. Re-seeded after.
  P6 security list (for verify): the console's lock is `auth` + `permission:platform.*` + `EnsurePlatformOperator`
  (role `operador` AND `firm_id` null) on all 7 routes (`routes/api.local.php`); `RoleService::refuseOperatorOnlyKeys`
  refuses `platform.*` to any non-administrator role; the firm a console route touches is chosen by the route id
  in `PlatformFirmRepository::findFirmById` (404 `firms.notFound`); `FirmScope` lifted only in
  `PlatformFirmRepository::countLeadsByFirm`/`countLeadsOfFirm` (counts); a login is refused/reset in
  `FirmProvisioner::provideManager` (only the firm's own `gestao` is reset, sessions deleted; any other
  username 422, untouched); a new manager's firm is stamped by `UserService::create` under `CurrentFirm::runAs`.
  The operator's own firm stays `ResolveCurrentFirm`'s (AM1, unchanged): platform firm, `X-Firm` → 403.
  What changed: `SuperAdminSeeder` (`battoni` firm null); Auth `permission-groups.local.php` (`platform` group:
  `platform.firms`, `platform.consent`), `RoleService` (`OPERATOR_ONLY_KEY_PREFIX`, 422
  `rolesAndPermissions.operatorOnlyKey`), `UserService::resetPassword`/`findByUsername`; middleware
  `EnsurePlatformOperator` (alias `platform.operator`, 403 `platform.operatorOnly`); Firm: `FirmProvisioner::provideManager`
  + race catch (Known Gap retired), `FirmLookService`, `UpdateFirmLookDTO`, `FirmManagerDTO`, `ManagerLogin`,
  `Rules/ReadableUnderWhite` (shared with `UpdateBrandRequest`), `PlatformSettings::updateConsentDefault`,
  `MailBrand::siteUrlOf` public; new module `app/Modules/Platform` (controllers, requests, service, repository,
  resources, RULES.md with the AM1 Known Gap, CHANGELOG 1.0.0); locales: the roles screen's `platform` group,
  `consent` label and `operatorOnlyKey`. Versions: Auth 2.14.0, Firm 1.9.0, database 1.28.0, locales 1.14.0,
  Platform 1.0.0. Spec C15.
- **F4b Operator console — SPA** (A29, A30; R24, R25) · 14/11 · **FULL GATE**: full Pest 2118 (no API code
  changed; only the Platform module's RULES/CHANGELOG), all green · full Vitest 1424 (`--maxWorkers=2`; +33:
  `MAddEditFirmForm.spec` 11, `MFirmModulesForm.spec` 4, `MFirmManagerForm.spec` 4,
  `FirmsView.view.integration.spec` 6 (A29), `ConsentDefaultView.view.integration.spec` 5, `navItems.local.spec`
  +1 (and 2 extended), `HomeView.spec` +2), all green · full Playwright 210 (+2: `platform/console.spec.ts`, A30),
  all green, none flaky (`test-results/.last-run.json` passed, no retry artifacts) · check-app (aliases 34 in all
  three, vue-tsc), check-api (Pint, PHPStan), mirror check, wt-test, sanitize (ESLint, Prettier, sort-locales)
  green; check-portal and check-cortex skip themselves here · vue-conventions, design-conventions and arcus reviews
  inline (fixed: `FirmsView`'s one-line computeds split by a blank line, the subdomain link given `touch-target`;
  arcus: only the API Platform RULES Known Gap retired) · pre-commit green 14/11/2026 — every step ran.
  Red first: every new spec failed before the code (the Platform specs on missing files; the rail's 3 platform
  cases and HomeView's operator redirect on assertions); the HomeView "keeps a person with a firm" case and the
  rail's existing cases held, as they should. Mutations seen red: the modules form's dependency block off (1), the
  new firm not prepended (1), the look validation skipped (1), the operator redirect off (e2e A30 red on the URL).
  Live (worktree API on 8001, HTTP with a cookie jar, W60): `battoni` at the root → `firm` null, `is_operator`
  true; `POST platform/firms` "Ipê Contábil"/`ipe` → `http://ipe.localhost:5173`, `gestao.ipe`, 16-char password;
  `POST …/manager` `gestao.ipe` → reset (`created` false); `gestao.ipe` signed in with `X-Firm: ipe` (firm ipe,
  role gestao) and got 403 on `platform/firms`. Re-seeded after (`migrate:fresh --seed`).
  What changed (app.balancia): new module `src/modules/Platform` (constants, interfaces, 7 services, routes
  `/plataforma/escritorios` + `/platform/firms`, `/plataforma/consentimento` + `/platform/consent`, molecules
  `MAddEditFirmForm`, `MFirmModulesForm`, `MFirmManagerForm`, `MOneTimePassword`, views `FirmsView`,
  `ConsentDefaultView`, RULES 1.0.0, CHANGELOG); `@PlatformModule` alias (vite, vitest, tsconfig; config-rules
  1.5.0); `routes.local.ts`; rail "Plataforma" in `navItems.local.ts` (TheNavbar 1.10.0); `HomeView` sends the
  firm-less operator to the console (Home 3.7.0, HomeView 1.2.0); locales `platform` group + 3 `navigation` keys,
  `sort-locales.mjs` registers `platform` (locales 1.15.0); e2e 1.20.0. api.balancia: Platform RULES 1.0.1 (Known Gap
  "No SPA yet" retired). Spec: no C# (W57–W59 stay inside R25's wording).
- **F6a Beta signup — API** (A31; R29, D29) · 14/11 · `tests/Feature/Lead/BetaSignupTest.php` 30 tests (new).
  Gate: Pest dirs Lead, Notification, Access, Pipeline, Firm, Mail, Arch 698 + Diagnostic, Metrics,
  `MailSenderTest`, `DtoValidatedInputTest` 111, all green; Pint, PHPStan, mirror check green (`make check-api`,
  `make sync-mirror-check`); arcus review inline (1 finding fixed: Lead RULES `based-on` bumped with `version`).
  Phase gate green 14/11/2026 — NOT the full `/battoni-pre-commit`: skipped `check-app`, `sanitize`, Vitest and
  Playwright (no app.balancia file changed, no e2e file in this phase; plan Defaults/D30), `check-portal` (no portal),
  `check-cortex` (skipped by design here).
  Red first: 24 of the 29 first tests failed before the code (the 5 tenant-404 cases held with no route).
  Mutations seen red: `platform.firm` off the POST (1: the "404 before validation" case), BOTH the middleware and
  `BetaSignupService`'s guard off (4: the tenant/default/`X-Firm: hub`/consent-read 404s), consent `accepted` →
  `boolean` (1), throttle off (1), `mailTeam` off (1), bell off (1), consent words not from `ConsentTextService` (1),
  token born live (1), UF not upper-cased (7), band label not translated in the e-mail (1). Not caught alone: the
  service guard with the middleware on (defence in depth).
  Live (worktree API on 8001, W67): `GET public/beta-signups/consent` at the root → hub's v1 words; POST header-less
  201, with `X-Firm: franco` 404, with `X-Firm: hub` 404; one `beta_signup` bell row (`gestao.hub`) and the
  e-mail in `laravel.log`. The local DB keeps that one `beta` lead ("Contábil Teste") on hub — handy for F6b's chip.
  What changed: Lead (1.9.0) `LeadChannel::Beta`, `BetaClientsBand`, `PublicBetaSignupController`,
  `BetaSignupRequest`, `BetaSignupDTO`, `BetaSignupService`, `LeadService::recordBetaSignup`,
  `ConsentTextService::forFirm`, `PublicBetaSignupResource`, `Mail/BetaSignupMail` + `BetaSignupMailDTO`, Known Gap
  "no dedupe"; Notification (1.5.0) `BetaSignupNotification` (`beta_signup`), `TeamNotifier::mailTeam`; middleware
  `EnsurePlatformFirm` (`platform.firm`, `bootstrap/app.php`); routes `POST public/beta-signups`
  (`throttle:5,1,beta-signup`, `platform.firm`, `brand`) and `GET public/beta-signups/consent` (`routeClasses.php`:
  both public); mail views 1.4.0 `beta-signup` (+ text), `mail.beta_signup.*` pt_BR/en, `/mail-preview/beta-signup`.
  Spec: no C# (W61–W66 stay inside R29/D29).
- **F6b Product site on the root — SPA** (A32–A34; R28, R29; W66 fixed) · 14/11 · Vitest full 1446 (199 files), all
  green — new: `ProductLandingView.view.integration.spec` 8, `MBetaSignupForm.spec` 7, `productSite.spec` 5, `MLeadCard`
  +1 (Beta chip), `MNotificationBell` +1 (`beta_signup`); Playwright `e2e/product/landing.spec.ts` 11 (new) + the dirs the
  shell and the routes touch (`e2e/site`, `brand`, `diagnostic`, `tenancy`): 78 run, all green; Pest Firm, Lead, Platform,
  Access 679 (+2 in `PlatformSeedersTest`), all green. Gate: `make check-app` (aliases + vue-tsc), `make check-api` (Pint
  `--test` + PHPStan), `check-portal` (no portal — skipped by the target), `sync-mirror-check`, `sanitize` (lint, format,
  sort-locales), `wt-test` (128) green; vue/design/arcus reviews inline (1 finding fixed: the band pick moved out of the
  template into `onBandPick`). Phase gate green 14/11/2026 — NOT the full `/battoni-pre-commit`: skipped the full
  Playwright suite and the full Pest suite (plan Defaults/D30: touched dirs only), `check-cortex` (skipped by design here).
  Red first: the 3 new Vitest files failed on import and the chip/bell cases on the missing key before the code; the API's
  2 seeder cases failed before `BETA_CONSENT`. The e2e file was written after the components (W74). Mutations seen red:
  `loadHomeView`/`firmSiteOnly` always platform (3), consent check off in the form (1), the seeder's "only at version 1"
  guard off (2), the hero lede in `text-muted` (the e2e contrast sweep, 1.21:1 light / 2.53:1 dark).
  Live (worktree API on 8001 after `migrate:fresh --seed`, HTTP with cookie jars, W73): `GET public/beta-signups/consent`
  at the root → v2, the beta words; `POST public/beta-signups` 201; `gestao.hub`'s `GET leads` has the lead with channel
  `beta`; `reinaldo`'s (franco, 40 cards) has none. The local DB keeps that lead ("Contábil Ao Vivo") on hub.
  What changed: Site (1.8.0) `ProductLandingView`, organisms `OProductHero`, `OProductUrgency` (W70), `OProductHowItWorks`,
  `OProductModules`, `OProductBeta`, `OProductFaq`, molecule `MBetaSignupForm`, services `GetBetaConsentService`,
  `SignUpForBetaService`, `productSite` (`loadHomeView`, `firmSiteOnly`, `scrollToSection`, `useProductSite`), constants
  `PRODUCT_*`, `BETA_MESSAGE_MAX_LENGTH`, enum `BETA_CLIENTS_BAND`, locales `site.product.*` (pt-BR + en);
  `ThePublicLayout` product mode (nav, CTA, footer); `/` route → `loadHomeView` (W68), `/reforma/:slug` and Diagnostic
  (1.5.0) `/diagnostico` → `firmSiteOnly` (W69); Pipeline (1.6.0) `LEAD_CHANNEL.BETA` + chip; Notification (1.3.0)
  `beta_signup`; helpers (1.16.0) `firmSiteUrl`; env `DEMO_FIRM_SLUG` (`VITE_DEMO_FIRM_SLUG=alvorada` in `.env.example`,
  `.env.test` and this worktree's `.env`); API database (1.29.0) `PlatformFirmSeeder::BETA_CONSENT` as hub's v2 (W71).
  Spec: no C# (W68–W74 stay inside R28/R29/D23/D24).
- **F5a Firm settings — API** (A35–A38; R30–R33; AM2; W31 closed) · 14/11 · full Pest 2233 (new: `Firm/FirmSettingsTest` 16,
  `Auth/FirmUsersTest` 19, `Booking/SpecialistHoursTest` 15, `Lead/ConsentVersionEndpointTest` 9; `SeededRolesTest` +1; the route
  matrix's cases for 7 new routes), all green · Vitest full 1448 (`--maxWorkers=2`; +2: `ThePublicLayout.spec` credentials case,
  `ThePublicLayout.noCredentials.spec`), all green · Playwright `e2e/site` 25 (the footer's dir; no e2e file added or edited),
  all green · `make check-app` (aliases 34, vue-tsc), `make check-api` (Pint, PHPStan), `check-portal` (no portal, skipped by the
  target), `sync-mirror-check`, `sanitize` (lint, format, sort-locales) green; vue, design and arcus reviews inline (fixed: the
  settings request's three `max:255` folded into `TEXT_MAX_LENGTH`, a redundant comment in `ThePublicLayout` dropped). Phase gate
  green 14/11/2026 — NOT the full `/battoni-pre-commit`: skipped the full Playwright suite (plan Defaults/D30; only the touched
  `e2e/site` dir ran) and `check-cortex` (skipped by design here).
  Red first (negative tests written first, security): 52 of the first run's 69 cases (the four new files + `SeededRolesTest`) failed before the code (the guest 401s, the
  team's 403s on `auth/users`, and AM2's 404s on another firm's/the operator's account already held from F1a — as they should);
  both new layout cases failed before the footer change. Mutations seen red: `TeamRole` off (2), the create's firm stamp nulled
  (4), the bookable filter off (1), a re-flag resetting hours (1), the update's flag ignored (1), the look in the settings answer
  (1), `firm.settings` off the routes (2), hours' closing-after-opening rule off (1), the consent author dropped (2), the
  `{escritorio}` rule off (1), `credentials` off `public/firm` (2), the consent history unscoped (2).
  P6-style list (user management is a privilege boundary): a role is refused in `AssignableRole` (key cap) AND `TeamRole`
  (`operador`/`parceiro` from any firm member); `firm_id`/`partner_id` have no rule (never reach `UserService`); every user read by
  id goes through `findFirmUserById` (F1a); the settings, consent and hours routes take no id but the specialist's, and work on
  `CurrentFirm` (`FirmScope` 404s another firm's specialist).
  Live (worktree API on 8001, HTTP with a cookie jar, W80): `helena.alvorada` → `GET firm/settings` alvorada, credentials null;
  `PATCH` credentials + `brand_primary` → `public/firm` shows the line, the colour unchanged; consent v2 201 with Helena as author,
  history [2, 1]; `POST auth/users` with role `operador` 422 (`cannotAssignUnheldRole` + `roleNotAssignable`); `GET specialists`
  Bruno, Camila; `X-Firm: franco` 403. Re-seeded after (`make fresh-seed`).
  What changed: Firm (1.10.0) `FirmSettingsController` (`GET/PATCH firm/settings`), `UpdateFirmSettingsRequest`,
  `UpdateFirmContactDTO`, `FirmSettingsResource`, `FirmSettingsService::current`/`updateContact`, `firms.credentials` (+ `Firm`,
  `PublicFirmResource`); Auth (2.15.0) `Rules/TeamRole`, `is_specialist` on the user requests/DTOs, `UserService` starts a newly
  flagged specialist through Booking, `ResolvesActorPermissions::actorIsPlatformOperator`, permission group `firm` (`firm.settings`);
  Booking (1.6.0) `SpecialistHoursController` (`GET specialists`, `GET/PUT specialists/{id}/hours`), request, DTO (`#[Present]`),
  `SpecialistResource`, `SpecialistHourResource`, `SpecialistService::startOnFirmHours`/`list`/`find`/`updateHours`, bookable =
  flagged; Lead (1.10.0) `ConsentVersionController` (`GET/POST firm/consent-versions`), `StoreConsentVersionRequest`,
  `StoreConsentVersionDTO`, `ConsentVersionResource`, `ConsentTextService::historyOfCurrentFirm`/`createForCurrentFirm`,
  `FirmConsentVersion::author()`; database (1.30.0) `create_firms` + `credentials`, `FirmSeeder::CREDENTIALS`,
  `RoleSeeder::GESTAO_FIRM_KEYS`; routes in `api.local.php` (7, `routeClasses.php`: staff). app.balancia: `ThePublicLayout` reads
  `firm.credentials` (no block when null, none on the product site), `PublicFirm.credentials`, `site.footer.credentialsText` removed,
  `rolesAndPermissions.groups.firm` (locales 1.16.0); Site (1.8.1) Known Gap retired; `helpers/RULES.md` table re-padded by Prettier
  (sanitize). Spec C16, C17.
- **F5b Firm settings — SPA** (A39, A40; R30–R33) · 14/11 · Vitest full 1477 (`--maxWorkers=2`; +29 in FirmSettings:
  `FirmContactView` 5, `FirmTeamView` 6, `FirmSpecialistsView` 6, `FirmConsentView` 7, `MAddEditTeamMemberForm` 5; `navItems.local.spec`
  2 cases extended), all green · Playwright `e2e/firm-settings/settings.spec.ts` 3 (new) + `e2e/navigation` + `e2e/users` = 28, all green,
  stable over 3 runs with `--retries=0` · Pest not run (no api.balancia change) · `make check-app` (aliases 35, vue-tsc), `make check-api`
  (Pint, PHPStan), `sync-mirror-check`, `sanitize` (lint, format, sort-locales) green; vue, design reviews inline (fixed: watchers moved
  to named handlers, a `window` identifier shadowing the global renamed `span`, ref order, weekday toggles `gap-3`). Phase gate green
  14/11/2026 — NOT the full `/battoni-pre-commit`: skipped the full Playwright suite (plan Defaults/D30; only this phase's e2e file plus
  `navigation`/`users`), the full Pest suite (no API change), `check-portal` (no portal) and `check-cortex` (skipped by design here);
  arcus review not run (no PHP touched).
  Red first: the e2e file was written before the components and failed (3/3); the 5 Vitest files failed on import and the 2 rail cases
  on the missing entries before the code. Mutations seen red: preview not filled (1), `{escritorio}` check off (1), every role offered
  (1), new password not shown (1), reset sending more than the password (1), hours weekday check off (1), the specialist's saved week
  not put in its row (1), a 480px team list (e2e overflow 125px — see Pitfalls: first measured green on the document alone).
  Live (worktree API on 8001, Python cookie jar, W82): `helena.alvorada` → consent history [1], POST v2 201 author Helena, a text without
  `{escritorio}` 422 `leads.consentPlaceholderMissing`; `auth/roles` readable; `POST auth/users` (equipe, specialist, a browser-style
  16-char password) 201 on alvorada, the new login signs in with it; role `parceiro` 422 `users.form.roleNotAssignable`; `GET specialists`
  lists the new person; reset 200; archive → inactive. Re-seeded after (`make fresh-seed`). "A new diagnostic stores v2, an old lead keeps
  v1" stays Pest-proven (F5a A38), not re-run live.
  What changed: new module FirmSettings (1.0.0) — views `FirmContactView`, `FirmTeamView`, `FirmSpecialistsView`, `FirmConsentView`;
  molecules `MBusinessHoursEditor`, `MAddEditTeamMemberForm`, `MTeamPasswordForm`, `MSpecialistHoursForm`; composables
  `useOneTimePassword` (W81), `useApiRefusal`; 8 services; routes `/gestao/escritorio|equipe|especialistas|consentimento` (+ en
  `/management/firm|team|specialists|consent`); rail: four children at the end of "Gestão" behind `firm.settings` (TheNavbar 1.11.0, W83);
  locales (1.17.0) `firmSettings.*`, `navigation.firm*`, `users.form.roleNotAssignable`, `leads.consentPlaceholderMissing`; config (1.6.0)
  `@FirmSettingsModule` alias, `primevue/radiobutton` in `optimizeDeps`; e2e (1.21.0). Spec: no C# (W81–W83 stay inside R30–R33).
- **F4c Logo upload and view-as — API** (A41, A42; R26, R27; AM1, AM10) · 14/11 · **security-sensitive — flagged for the verify review (P6)** ·
  full Pest 2323 (+90: `Platform/ViewAsTest` 22, `Platform/FirmLogoTest` 18, and 50 more dataset rows from the five new routes in
  `Access/Phase4AccessTest` and the route matrix), all green · Vitest and Playwright not run (no app.balancia change; plan Defaults/D30) ·
  Pest dirs Platform, Auth, Firm, Access re-run after the last edit, 1032 green · `make check-api` (Pint, PHPStan), `make check-app`
  (aliases 35, vue-tsc), `sync-mirror-check`, `sanitize` green; arcus review inline (fixed: concrete paginator type for
  `ApiResponse::paginated`, a named boolean in `LogoImage`, the "IP behind a proxy" gap written down). Phase gate 14/11/2026 — NOT the
  full `/battoni-pre-commit`: skipped the Vitest and Playwright suites (no app.balancia change, D30), `check-portal` (no portal) and
  `check-cortex` (skipped by design here). No live HTTP check: the phase's Done-when is the Pest dirs; F4d's live round covers it.
  Red first: 38 of the 39 first tests failed before the code (the unknown-firm logo 404 held: no route). Mutations seen red: the
  operator check in `ViewAsService::find` off (caught only after adding "its own operator placed in a firm" — the firm-user cases never
  reach `ViewAsFirm`), the row-owner check off, a closed row honoured, the platform-firm guard off, nesting allowed, the client's MIME
  instead of `finfo`, the replaced file kept, logout not closing, the sign-in listener unregistered. Not caught: dropping the
  `getimagesize` parse in `LogoImage` (defence in depth: `finfo` already refuses a PNG signature over junk).
  P6 security list (for verify): **a file is accepted** in `UploadLogoRequest` → `Platform/Rules/LogoImage` (`finfo` type in
  `FirmLogoService::EXTENSIONS` AND `getimagesize` parses the same type) → `mimetypes` → `max:512` → `dimensions` ≤ 1024; stored by
  `FirmLogoService::replace` as `firms/<id>/logo-<40 random>.<ext from finfo>` on `public`, old file deleted only under that firm's
  folder; operator only (`platform.firms` + `platform.operator`), the manager has no route (D19). **A firm is chosen** in
  `ViewAsService::current` (firm-less `operador` + session key = id of an OPEN row owned by that user + firm not platform), read by
  Firm's `ViewAsFirm` → `ResolveCurrentFirm::resolveSignedIn` (only for a firm-less user; `X-Firm` still 403, W9) and `auth/me`.
  **A view-as starts** only in `ViewAsService::start` (409 if active, 404 unknown, 422 platform firm); **ends** in `ViewAsService::end`
  (`DELETE platform/view-as` → `sair`, `AuthController::logout` → `logout`) and `closeLeftOpen` (`Listeners/CloseViewAsOnSignIn` on
  every `Login` event → `expirou`, which also stops another browser's open view-as). Permissions are the operator's own; the viewed
  firm's modules still gate (`modules.disabled` proven). Audit row: user, firm, `ip_address` (the direct peer — see Platform Known Gap),
  started/ended, reason.
  What changed: Platform (1.1.0) — `FirmLogoController`, `ViewAsController`, `UploadLogoRequest`, `Rules/LogoImage`, `ViewAsService`,
  `ViewAsSessionRepository`, `Models/ViewAsSession`, `Enums/ViewAsEndReason`, `Exceptions/ViewAsException`,
  `Listeners/CloseViewAsOnSignIn`, `ViewAsSessionResource`, `PlatformFirmResource.logo_url`; Known Gaps "until F4c the operator reaches
  other firms only through the console" and "no logo upload yet" retired with their reasons. Firm (1.11.0) — `FirmLogoService`,
  `ViewAsFirm` reads the open view-as; its own "until F4c…" gap retired. Auth (2.16.0) — logout closes the view-as. Database (1.31.0) —
  `create_platform_view_as_sessions` + `ViewAsSessionFactory` (worktree SQLite migrated). `AppServiceProvider` registers the listener.
  Routes: `POST/DELETE platform/firms/{id}/logo`, `POST platform/firms/{id}/view-as`, `DELETE platform/view-as`,
  `GET platform/view-as-log`. Spec: C18 (W86).
- **F4d Logo and view-as — SPA** (A43; R26, R27; AM10 local half) · 14/11 · Vitest full 1512 (`--maxWorkers=2`; +35: `MFirmLogoField` 6,
  `OViewAsBanner` 3, `ViewAsLogView` 3, `storageAsset.helper` 7, `viteProxy` 3, `ThePublicLayout.logo` 1, `FirmsView` +3, `ALogo` +4,
  `useFirmBrand` +2, `MFirmLogo` +1, `MNavbarBrand` +1, `HomeView` +1; `navItems.local.spec` 2 cases extended), all green · Playwright
  `e2e/platform/view-as.spec.ts` 3 (new) + `e2e/platform`, `navigation`, `brand`, `site/brands`, `tenancy` = 61, all green, view-as stable over
  3 runs with `--retries=0` · Pest not run (no PHP touched; only the api Platform RULES/CHANGELOG) · `make check-app` (aliases 35,
  vue-tsc), `make check-api` (Pint, PHPStan), `sync-mirror-check`, `sanitize` (lint, format, sort-locales) green; vue and design reviews
  inline (fixed: the log's "Endereço: <ip>" built from two strings → one key with `{ip}`; a failed "Sair" now says so with a toast instead
  of re-reading the session silently). Phase gate 14/11/2026 — NOT the full `/battoni-pre-commit`: skipped the full Playwright suite
  (D30; only this phase's e2e file plus the five related folders), the full Pest suite (no PHP change), `check-portal` (no portal) and
  `check-cortex` (skipped by design here); arcus review not run (no PHP touched).
  Red first: `e2e/platform/view-as.spec.ts` was written before the components and failed 3/3 (no logo image, no `firm-view-as`); the Vitest
  files failed 13 cases + 4 files on import before the code. Mutations seen red: the field's type check off (the SVG was previewed),
  the banner's brand reload dropped ("Sair" left Alvorada's brand). First green run of the e2e file inside the related folders was red 3/3
  once (the run's web server refused connections at start — `ECONNREFUSED`), green on the rerun and 3×3 alone: a server start race, not the spec.
  Live (worktree API on 8001 behind `VITE_API_PROXY_TARGET`, Vite on 5173, headless Chromium, `php artisan storage:link` run, W94): `battoni`
  via QA login-as at the root lands on `/plataforma/escritorios`; an SVG refused before sending ("Use uma imagem PNG, JPEG ou WebP…"); a
  240×80 PNG for Alvorada → 200, `logo_url` `http://localhost:8000/storage/firms/3/logo-<40>.png`, the console shows it from
  `/storage/...` (loaded); `alvorada.localhost:5173` header shows it (loaded 240×80; `GET /storage/...` on that host 200 image/png).
  "Acessar como suporte" → 201, lands on `/painel` with the banner "Você está acessando Alvorada Contabilidade como operador da plataforma ·
  Sair", the rail "Alvorada Contabilidade"; `GET leads` = Alvorada's board (7 columns, 40 leads); `auth/me` `view_as` alvorada; root
  `public/firm` alvorada; banner kept after a reload on `/plataforma/acessos`, in view at 390 with no horizontal scroll. "Sair" → 200
  `sair`, back on the console, banner gone, rail "Hub da Reforma"; log row alvorada/sair/127.0.0.1 and 3 rows on the screen; a second
  view-as then `auth/logout` → 200, audit row `logout` (earlier rows `expirou` from the script's re-sign-ins, W87). Servers stopped,
  uploaded file deleted, `make fresh-seed` after.
  What changed: app.balancia Platform (1.1.0) — `MFirmLogoField` (in `MAddEditFirmForm`'s look mode, `onLogoChange`), `OViewAsBanner`,
  `ViewAsLogView` (`/plataforma/acessos` + `/platform/view-as-log`, `platform.firms`), five services (`UploadFirmLogo`, `RemoveFirmLogo`,
  `StartViewAs`, `StopViewAs`, `GetViewAsLog`), `PlatformFirm.logo_url`, `ViewAsSession`, `PLATFORM_LOGO_TYPES`/`_MAX_BYTES`, error keys
  `platform.logo*`/`viewAs*`, "Acessar como suporte" on every row but the platform firm's (`FirmsView`); Known Gap "no logo/view-as" retired,
  "opt-in modules hidden from the rail during view-as" added (W93). ALogo (3.1.0) `src` with text fallback; MFirmLogo (1.1.0),
  MNavbarBrand (1.1.0), `ThePublicLayout` pass the logo; `useFirmBrand` (composables 1.9.0) `logoUrl` + `reload()`; helpers (1.17.0)
  `toStorageAssetPath`; `TheLocalOverlays.local.vue` mounts the banner; Home (3.8.0, view 1.3.0) keeps the operator in view-as; TheNavbar
  (1.12.0) "Acessos de suporte" under "Plataforma"; locales (1.18.0); e2e (1.22.0); config (1.7.0) `vite.config.ts` proxies `/storage`
  beside `/api` (local, test mode, preview). api Platform (1.1.1) RULES: Known Gap "`/storage` is outside `/api`" retired with its reason
  (F7's runbook keeps the production vhost, AM10). Spec: no C# (W89–W94 stay inside R26, R27).
- **F7 Deploy readiness — no deploy** (A44–A46; R34–R37; AM10; F4c Known Gap "audit IP behind a proxy" and F4d's W93 closed) · 14/11 ·
  full Pest 2354 on SQLite (`vendor/bin/pest --parallel`, +31: `HealthTest` 3, `EnvInventoryTest` 5, `ViewAsTest` +3 (view-as modules
  in `auth/me`, the audit address behind a trusted / an untrusted proxy), `Phase4AccessTest` +19 (F5a firm settings: team, partner and
  guest refused, another firm's specialist 404, another firm's header 403; F6a platform site 404 on a firm host; the A46 sweep check),
  1 more route-matrix row (the new public route),
  all green; **MySQL 8 not run** (W95: `mysql -uroot` refused, `ERROR 1045`, no password guessed — the runbook's "Database" section has
  the owner's three commands) · Vitest full 1513 (`--maxWorkers=2`; +1 `User/store.spec` hasModule during view-as), all green ·
  Playwright `e2e/platform/view-as.spec.ts` 3/3 `--retries=0` (fixture now carries `view_as.modules`) · `make check-api` (Pint,
  PHPStan), `make check-app` (aliases 35, vue-tsc), `sync-mirror-check`, `sanitize` (lint exit 0, format, sort-locales: no changes),
  `wt-test` green; `check-portal` and `check-cortex` skip themselves here (no portal; not the balancia upstream). Phase gate 14/11/2026 —
  `/battoni-pre-commit` without the full Playwright suite (feature-flow phase gate): every other step ran. Reviews inline: arcus (not
  applied, on purpose: `HealthController` runs its `select 1` itself, with no service/repository — a probe with no domain and no
  model), vue (no finding), design (no UI change — skipped as not applicable).
  Red first: W93's Pest case failed (`view_as.modules` null) and its Vitest case failed before the code; `HealthTest` 3/3 and
  `EnvInventoryTest` 5/5 failed (no route, no runbook); the A46 check failed on `GET health` (unregistered). The trusted-proxy cases
  passed on first run: Laravel's global `TrustProxies` already consults `trustedproxy.proxies` — what was missing is the config file and
  its env key, which `EnvInventoryTest`'s scan case guards (red without `TRUSTED_PROXIES` in `config/`). The F5a sweep rows passed on
  first run (F5a's own code already refused them; they are coverage by name, A46). Mutations seen red: the health route without
  `withoutMiddleware` (all three `HealthTest` cases: a session cookie, 404 on an unknown firm, 500 instead of 503); `PUT
  specialists/{id}/hours` dropped from the sweep list (A46 names it).
  Live (worktree API on 8001, no SPA needed): `GET http://localhost:8001/api/health` → 200 `{"data":{"status":"ok","db":"ok"}}`;
  on `alvorada.localhost:8001` the same, no `Set-Cookie`. Server stopped.
  What changed: `GET api/health` → `App\Http\Controllers\HealthController` (route in `api.local.php` without `StartSession`,
  `EnsureAccountActive`, `ResolveCurrentFirm`; classified `public`). `config/trustedproxy.php` (`TRUSTED_PROXIES`, `.env.example`).
  `docs/deploy/runbook.md` (new): shape, wildcard DNS + DNS-01 TLS, one Nginx vhost for `<root>` and `*.<root>` serving `dist/`,
  `/api/` to PHP-FPM and `/storage/` by alias on every host (AM10), session/Sanctum/CORS per host, trusted proxies, health, queue worker
  (5 queued mails) and cron with its three commands, per-firm mail (D11), backups, first/every deploy, "folded migrations end at the
  first deploy", Database (W95 + owner steps), env inventory API + SPA. Auth (2.17.0) + Resources (2.3.0): `platform.view_as.modules`.
  api Platform (1.1.2): Known Gap "logged IP is the direct peer" retired. app User (2.3.0): `hasModule` reads the viewed firm's modules
  during a view-as; app Platform (1.2.0): Known Gap "opt-in modules hidden from the rail during a view-as" retired (W93 → W96); e2e
  (1.22.1). Spec: no C# (W95–W100 stay inside R26, R34–R37).
- **F9a LGPD — API** (A48, A49; R38–R40) · 14/11 · full Pest 2397 (+43: `Pipeline/LeadPrivacyTest` 19,
  `Firm/PublicPrivacyTest` 5, `Firm/OffboardFirmCommandTest` 10, `Access/Phase4AccessTest` 2, `RouteMatrixTest` 7 rows for the three new routes),
  all green (parallel, SQLite in memory); Vitest and Playwright not run (no app.balancia change) · phase gate 14/11/2026 — NOT the full
  `/battoni-pre-commit`: ran `make check-api` (Pint + PHPStan green), `make check-app` (aliases + type-check green),
  `make sync-mirror-check` green, the full Pest; skipped `make sanitize` and `test-all`'s Vitest/e2e (no app.balancia file touched),
  `check-portal` (no portal), `check-cortex` (skipped by design here); vue and design reviews not applicable (no app change);
  arcus review inline (findings fixed: `logout()` on the guard wrote `users` in the offboarded branch → session invalidate only;
  two nullsafe calls on non-null timestamps; `role?->slug` on a Model → `instanceof Role`).
  Red first: the three new files and the access rows failed before the code (42 failed of 600 in the touched folders; the two
  "another firm's lead → 404" cases passed at once — the route was unregistered, so 404 for every lead). Mutations seen red:
  `permission:firm.settings` dropped from both routes (team 403 cases, 2), the idempotence guard removed (1), `FirmResolver`
  ignoring `offboarded_at` (2), the export reading the lead without the firm scope (2).
  Live (worktree API on 8001, Python urllib, no SPA): `GET public/privacy` with `X-Firm: alvorada` → 200 controller Alvorada,
  operator "Hub da Reforma", `sharing: [partner_network]`; root → controller hub, `is_platform: true`; `equipe.alvorada` export →
  403; `helena.alvorada` export → 200 with the lead's e-mail; anonymise → 200, `contact_name` null, first line `dados.anonimizados`;
  again → 200, same `anonymised_at`, one line. Server stopped; `make fresh-seed` re-run after.
  What changed: `GET public/privacy` (`PublicPrivacyController`, `PublicPrivacyResource`, stable keys, W104);
  `GET leads/{id}/export` + `POST leads/{id}/anonymise` (Pipeline, `leads.update` + `firm.settings`, W101) over
  `LeadService::exportData` / `anonymise` (C19, W103); `firm:offboard <slug> --confirm` (`OffboardFirm` → `FirmOffboarder`,
  C20, W102); `firms.offboarded_at` and `leads.anonymised_at` folded into their `create_*`; an offboarded firm is no tenant,
  nobody belongs to it, a session of its people 403 `firms.offboarded`, `forEachFirm` skips it. Docs: Firm 1.12.0, Lead 1.11.0,
  Pipeline 1.3.0, Auth 2.18.0 (`findAllFirmUsers`); Known Gaps: offboard anonymises leads only, offboarded firm still in the
  console, referral messages kept. Spec: C19, C20.
- **F9b LGPD — SPA** (A47; R38, R39) · 14/11 · full Vitest 1523 (+10: `PrivacyView.view.integration.spec` 4,
  `LeadView.privacy.integration.spec` 4, `ThePublicLayout.spec` 1, `MDiagnosticContactForm.spec` 1; `routes.spec` case changed to list
  `/privacidade`), `--maxWorkers=2`, all green · Playwright: only the two new files, 7/7 green (`e2e/site/privacy.spec.ts` 4,
  `e2e/pipeline/lead-privacy.spec.ts` 3) — the full Playwright suite NOT run (phase gate) · full Pest 2397 (no API change), green ·
  phase gate 14/11/2026 — NOT the full `/battoni-pre-commit`: ran `make check-app` (aliases + type-check), `make check-api` (Pint +
  PHPStan), `make sync-mirror-check`, `make sanitize` (lint, format, sort-locales — nothing changed outside this phase's files; ESLint
  on `src` + `e2e` 0 problems), full Vitest, full Pest, the two new e2e files; skipped: the full Playwright run (`test-all`'s e2e, by
  the phase gate), `check-portal` (no portal), `check-cortex` (skipped by design here). Reviews inline: vue conventions (no finding
  left; the confirm is `useConfirm` + `ConfirmPopup` in the `<aside>`, celer-07), design conventions (role tokens, `text-brand-word`
  for the brand as a word, `touch-target` on the hand-written links, `gap-3` between the two data buttons); arcus not applicable
  (no api.balancia change).
  Red first: both e2e files failed before the code (6 of 7; the team case passed — nothing rendered yet), and the four Vitest files
  failed (no view, no buttons, no footer link, no consent link). Mutations seen red: `canManageData` without `firm.settings` (the
  team cases in Vitest and e2e), "Anonimizar" calling the API before the confirmation (e2e: a POST before the popup's yes).
  What changed: Site 1.9.0 — `/privacidade` (`PrivacyView`, `SITE_ROUTE_NAMES.privacy`, `GetPublicPrivacyService`, `PublicPrivacy`),
  open at the root too (W106, C21), every word `site.privacy.*`; the footer's `footer-privacy` link beside the copyright. Diagnostic
  1.6.0 — the consent's link to the notice, new tab, outside the label (W107). Pipeline 1.7.0 — the lead detail's "Dados do lead
  (LGPD)" panel for `leads.update` + `firm.settings` (W101): "Exportar dados" saves `lead-<id>-dados.json`, "Anonimizar" behind a
  `ConfirmPopup` that says it cannot be undone, then the API's anonymised detail; "Dados anonimizados em …" for every reader (W108);
  the `dados.anonimizados` timeline sentence by `via`. Locales 1.18.1 (also `firms.offboarded`, W110); e2e 1.23.0 (RULES: a confirm
  popup is clicked without a scroll). Spec: C21.
- **F7b MySQL fix** (R36; retires W95; added by the coordinator after the owner gave the MySQL login, plan.md phase order) ·
  14/11 · MySQL 8.0.41 (strict default `sql_mode`): `migrate:fresh --seed` with the local seeders (Franco, hub, Alvorada, 2629 + 2287
  NF-e) clean on `balancia_r4`; **full Pest 2399 on SQLite AND 2399 on MySQL (`balancia_r4_test`), all green** (+2: `SchemaIdentifierLengthTest`,
  the slug-collision case in `AuthHardeningTest`); `make test-mysql` itself ran green (2399). Vitest and Playwright not run (no
  app.balancia change). Pint, PHPStan (`make check-api`), mirror check green. pre-commit green 14/11/2026 for the steps that apply: the
  full `make pre-commit` was not run (sanitize, `wt-test`, Vitest and e2e skipped — API, tests and docs only).
  What changed: `client_contracts`' five-column unique named `client_contracts_period_unique` (the generated name was 66 > 64,
  SQLSTATE 1059 — the only long name; the test walks every table, column, index and foreign key name, red on the old migration).
  `RoleService` also matches MySQL's index-named unique message (`roles.roles_name_unique` / `roles_slug_unique`): a name race was a
  500 and a slug collision never retried on MySQL (both cases red on MySQL before the fix). Tests only: MySQL sorts a JSON object's
  keys, so 23 assertions on JSON values use `toBeIgnoringKeyOrder` / `assertJsonPathIgnoringKeyOrder` (`tests/Pest.php`); six
  seeder tests ask for Franco's id instead of `1` (auto-increment is not rolled back); `PlatformFirmsTest` matches backtick quoting;
  `AddressBlockTest` drops its throwaway tables (DDL outlives the test on MySQL). Database 1.32.0 (RULES: identifier length, JSON
  key order), Auth 2.18.1. Runbook → Database rewritten with the proof and the repeat commands; "Open before go-live" loses the
  MySQL line. No `whereRaw`/`selectRaw` needed a change (all portable `CASE`/`COUNT`/`SUM`), no JSON or text default exists. W112.
## Next
1. Merge #4 (run tooling) first, then review and merge #5. Read "Decided while you were away" (W1–W127) and spec.md → C1–C24 first.
2. Owed: the human QA round (`/battoni-new-qa-session rnc-4` turns qa-script.md into the doc); 390 px steps the Chrome window could not reach are covered by Playwright where marked.
3. Open Known Gaps for the owner: offboarding of partners/portfolio/contracts/NF-e/assistant notes; cross-firm username availability; landing news line source; 401 during view-as keeps the cached brand until the next public/firm answer.
## Pitfalls
- (F1a) `UserFactory` now puts every user in the default firm (`franco` under phpunit), creating it
  when absent. A test that creates `Firm::factory(['slug' => 'franco'])` AFTER a user would collide
  on the unique slug — create firms first. A test meaning "no firm" passes `'firm_id' => null`.
- (F1a) A signed-in user with no firm and no platform firm row → 403 `firms.required`; a test with
  a firm-less operator creates `hub` (`is_platform`) itself.
- (F1a) A signed-in user sending `X-Firm` of another firm is now 403 (D5): a test that sets
  `withHeader` keeps it for every later request in the same test — `flushHeaders()` between actors.
- (F1a) Sanctum's stateful list is inert in this API (sessions start in the api group, guard `web`):
  an unlisted Origin is not a 401 (W4). Host-only cookies and CORS are what separate hosts.
- (plan) `phpunit.xml` pins `DEFAULT_FIRM_SLUG=franco` (D6): a test about the platform firm must
  create `hub` itself and send no `X-Firm`.
- (plan) From F1b, `localhost:5173` is the PLATFORM firm, not Franco: Franco is
  `franco.localhost:5173`. Never use `127.0.0.1` — cookies and Sanctum's stateful list are per host.
- (plan) The SPA reaches the API only through Vite's `/api` proxy (D4); a direct `localhost:8000`
  call from a firm host carries no session.
- (F1b) The e2e suite runs on `franco.localhost` and `TheRouteGuard` asks `GET public/firm` on every
  hard navigation there: `seedAuthSession` answers it; a spec that starts without that fixture and
  counts console errors must mock `**/api/public/firm**` itself.
- (F1b) A spec about another host swaps only the hostname of `baseURL` (`tenancy/firm-host.spec.ts`).
- (F1b) The main checkout's `php artisan serve` held port 8000 during F1b and stopping it was refused
  by the permission layer: the live check served this worktree's API on 8001 with
  `VITE_API_PROXY_TARGET=http://localhost:8001 npm run dev`. Stop the main stack before `make serve-*`.
- (F2a) `public/firm` now answers Franco's `short_name` and `proof` (no longer null): the landing's
  proof strip reads the firm's four points; Franco's `tagline` stays null because `tagline` drives
  both the landing kicker and the footer line (W17). F2b/F2c decide the SPA side.
- (F2a) A firm with no consent version gets v1 from the platform default the first time it is read
  (`ConsentTextService::currentVersion`): a `GET`-shaped answer (`PublicLeadResource`) can write that
  row. A test about "no version yet" checks the table before any diagnostic call.
- (F2a) A mail DTO needs a `MailBrand` (`MailBrand::fromFirm($firm, $brand)` or `::platform()`);
  links in e-mails are on `<slug>.localhost:5173` (C6), so a test asserting a URL names the firm host.
- (F2a) A seeder with dependencies in `run()` is called `app()->call([app(X::class), 'run'])` or
  `$this->seed(X::class)`, never `->run()` bare.
- (F2b) The firm's palette is painted from `public/firm` at runtime on every page; the theme file is
  `hub` (neutral slate). An e2e spec that mocks no `public/firm` measures the hub ramp — or, if the main
  checkout's API holds :8000, Franco's real row through the test server's proxy (seen in
  `theme/contrast.spec.ts` on `/login`). Measure contrast with a mocked firm, never by accident.
- (F2b) `.p-button` is `position: relative` and outvotes Tailwind's `absolute`: the drawer's close
  button is a flex item, so a `w-full` sibling squeezed it to 38px (touch-chrome spec). Siblings there
  take `min-w-0 flex-1`.
- (F2b) Under heavy machine load (load average 55 during F2b, other runs alongside) the full Vitest
  run times out a different 3–4 unrelated specs each time; `npx vitest run --maxWorkers=2` ran
  1327/1327 green. A failure that moves between runs is the load, not the code.
- (F2b) `useFirmBrand` reads `sessionStorage` at module load: a Vitest spec about it calls
  `vi.resetModules()` and imports it fresh, and clears `sessionStorage` in `beforeEach`.
- (plan) `battoni` signs in only at the root (no firm since F4a).
  _Retired 14/11/2026 (F4a):_ "`battoni` belongs to Franco until F4a" — moved.
- (F2c1) The role is `gestao` and the paths are `/gestao/*` (`/management/*`); `/reinaldo` and `/ceo`
  match no route. A local DB seeded before F2c1 still holds a `ceo` role: `make fresh-seed`.
  _Retired 14/11/2026 (F2c1):_ "The role is `ceo` until F2c renames it" — renamed.
- (F2c1) A scripted `\bceo-` also matches `$ceo->` in PHP — two files had to be put back; a later bulk
  rename anchors on what follows the token, not only a word boundary.
- (F2c1) The full Playwright run took 1.1 h under machine load with 4 flaky specs passing on retry;
  re-run the flaky files alone with `--retries=0` before calling one red.
- (F2c2) A locale string that needs the host firm writes `{firmShort}` or `{firmName}`, never `{firm}`:
  `{firm}` is a parameter the caller passes (portal, repricing letter). Vitest's `setup.ts` fills the
  host names with Franco; a spec about another firm calls `setFirmNames` itself.
- (F2c2) `ALogo` with no `name` draws nothing — use `MFirmLogo` for the host firm's mark.
- (F2c2) `src/test/noTenantNames.spec.ts` and `tests/Arch/NoTenantNamesTest.php` fail on any
  Franco/Reinaldo/Willy/APW outside comments, specs and `test/` folders, and on "RNC" outside the
  Channel module (locales: outside a `channel` key).
- (F3a) `FirmFactory` gives a firm EVERY module (`channel`, `brands` included); the model's default is
  none. A test about a module being off sets `modules` itself (`forceFill(['modules' => …])->save()`),
  and a firm built with `new Firm` or `Firm::create` has none.
- (F3a) The platform firm `hub` is seeded with no module: a firm-less operator (from F4a) or any root
  visitor gets 404 `modules.disabled` on every opt-in route, and the root's chat start 422 — expected,
  not a bug, until F3c hides them.
- (F3a) `module:<key>` is the LAST middleware on a route: a guest still gets 401 and a wrong role 403
  before the module's 404. A new opt-in route appends `->middleware('module:<key>')`, and
  `routes/api.local.php`'s header says which key.
- (F3a) Writing `firms.modules` goes through `FirmModulesService::set($firm, $all, $actor)` — the WHOLE
  opt-in list, not a delta; core keys are dropped, `channel` changes need the operator.
- (F3b1) A firm is made only by `FirmProvisioner` (`firm:create`, F4a's console): it validates first,
  then writes in one transaction. Sector pages, consent, users and specialist hours go through
  their own module's service (`SectorPageService::startFirm`, `ConsentTextService::startFirm`,
  `UserService::create`, `SpecialistService::makeBookable`) — F3b2's seeders reuse those, not copies.
- (F3b1) The SPA sends `X-Firm` from its host; a curl through Vite's proxy on `acme.localhost:5173`
  without that header lands on the platform firm (`hub`), not acme. Send `X-Firm: <slug>` as the SPA does.
- (F3b2) A demo seeder runs once per seeded firm through `Concerns\SeedsEachDemoFirm::forEachDemoFirm`
  (Franco, then Alvorada when it exists); a new one names its module so a firm without it is skipped,
  takes people from the firm's roles, and puts the firm's slug in any global key (usernames, e-mails).
- (F3b2) `DemoFirmSeedTest` runs the whole seed as `local` with the NF-e disk faked — `NfeSeeder`
  deletes `nfe/<firm id>/` first, and an unfaked disk would wipe a developer's seeded files. ~5 s a case.
- (F3b2) `make fresh-seed` now takes ~15 s (two firms' NF-e, ~4,900 XMLs).
- (F3c) A signed-in Vitest spec of a screen with an opt-in part gives the user a `firm` with its modules
  (`setUserAndPermissions({ ...user, firm: { modules, … } })`); without one `hasModule` is false and the
  part is gone. A payload without the `firm` key keeps the store's firm — `clearUser` or a new pinia resets it.
- (F3c) Every e2e spec that spreads `mockUser` gets Franco with every module (`fixtures/auth.ts`); a spec
  that builds its own user from scratch, or its own `public/firm`, must list the modules its screen needs.
- (F3c) A pt-BR address in an English e2e run is rewritten to its English twin before the guard runs:
  assert `/gestao/...` with `seedLanguage(page, 'pt-BR')`.
- (F3c) `public/firm` is read once per page load and kept (`useFirmBrand`): a Vitest spec that needs a
  firm WITHOUT a module in a file whose other cases had it mocks `usePublicFirm` in its own file
  (`DiagnosticView.chatOff.spec.ts`).
- (F4a) `battoni` has no firm: it signs in only at the root (`localhost:5173`, no `X-Firm`); on
  `franco.localhost` its login is the wrong-password 422. A test about the operator creates `hub`
  (`PlatformFirmSeeder`) and sets `firms.default_slug` to `hub`; `RoleLoginTest` no longer lists it.
- (F4a) A console route takes its firm from the route id, never `CurrentFirm`; the operator's own requests
  stay in `hub`. A 403 body carries the key under `error`, not `message` (`assertJsonPath('error', …)`).
- (F4a) A role can never hold a `platform.*` key except `operador` — a seeder or test granting one to
  another role through `RoleService` gets 422; `UserPermission` overrides are still refused at the route.
- (F4a) In this worktree's sandbox a Bash call mixing heredocs, `cp`, `sed -i` and git in one line is
  refused as "too complex"; write files with Write and run one plain command per call.
- (F3c) A Bash `python3 /dev/stdin file <<EOF` edit silently did nothing here — write the script to the
  scratchpad and run it by path.
- (F4b) In this sandbox `source ~/.nvm/nvm.sh` is refused; run Node 24 as
  `PATH=/Users/battoni/.nvm/versions/node/v24.19.0/bin:$PATH rtk vitest …` (or `rtk make e2e`).
- (F4b) `rtk make e2e` keeps only a truncated log of a green run; the outcome is
  `app.balancia/test-results/.last-run.json` (`status`, `failedTests`).
- (F4b) An e2e firm list mocked with two rows of the same `id` collapses in the `v-for` and the new-firm
  dialog's password never shows — give every mocked firm its own id.
- (F4b) The main checkout's `php artisan serve` still held :8000; the live check used :8001 again.
- (F6a) The beta routes 404 on every tenant AND on `X-Firm: hub` (AM9): the SPA's beta form must call them from
  the root host WITHOUT `X-Firm` — `ApiProvider` adds it only when the host has a slug (`FIRM_SLUG`), so the root is fine.
- (F6a) The beta form's consent words are the platform firm's current version — since F6b hub's v2, the beta words
  (`PlatformFirmSeeder::BETA_CONSENT`, W71); a test that counts hub's versions expects two after the seed.
  _Retired 14/11/2026 (F6b):_ "today the generic partner-introduction sentence" — the seeder now writes the beta's own.
- (F6a) A test that rings hub's team creates hub's people with `assistantPerson('gestao', firm: $hub)`;
  `PlatformManagerSeeder` (`gestao.hub`) is local-only.
- (F6b) `/` resolves its view from `useFirmBrand().load()` (`loadHomeView`): a spec or e2e at the root must answer
  `public/firm` with `is_platform: true`, or it gets the firm landing. A firm-host e2e that mocks no `public/firm` still
  gets the firm landing (a failed read is a firm).
- (F6b) PrimeVue's `Select` picks an option on `mousedown`: a Vitest spec fires `fireEvent.mouseDown(option)`; Playwright's
  real `click()` works as is.
- (F6b) A contrast helper that treats any colour ending in ", 0)" as transparent misreads an accent with no blue
  (`#f2a900` → `rgb(242, 169, 0)`): read the alpha (`e2e/product/landing.spec.ts` `alphaOf`). `e2e/site/brands.spec.ts`'s
  `ground()` has the same pattern and only works because no brand there has a zero blue.
- (F6b) Repeated logins in a live script hit the login throttle (429) a few accounts in — space them or log each account
  in once.
- (F5a) A specialist is bookable only while its person is flagged `is_specialist`: a test that builds a `Specialist` row for a
  person created without the flag gets no slots and no row in `GET specialists` — `assistantPerson(..., specialist: true)`.
- (F5a) `PATCH auth/users/{id}` with `is_specialist: true` makes the person bookable on the firm's hours only the first time; a
  person with a row (even switched off) keeps its old hours.
- (F5a) In this sandbox `curl` through `rtk` fails and a `php artisan serve &` inside a script never answered; the live check ran
  the server as a background task and a Python `urllib` script with a cookie jar on `127.0.0.1:8001` (API only — the SPA rule P1
  is about the browser).
- (F5b) `TheLayout` scrolls the back office in `.main-scroll` (`overflow-y-auto`, so x as well): a row wider than the screen scrolls
  THERE while `document.documentElement` stays the window's width. An e2e "no horizontal scroll" check measures both
  (`e2e/firm-settings/settings.spec.ts` `horizontalOverflow`); `platform/console.spec.ts` still measures only the document.
- (F5b) `auth/users` takes the password from the caller and has no generate route: the SPA draws it (`useOneTimePassword`); a live
  script that creates a login must send one.
- (F5b) A new PrimeVue component in a template must join `optimizeDeps.include` in `vite.config.ts` (`src/test/optimizeDeps.spec.ts`).
- (F4c) `logo_url` is `APP_URL/storage/...` (`http://localhost:8000/storage/...` locally) — it needs `php artisan storage:link`
  in the worktree's api.balancia, and Vite proxies `/api` only (AM10). F4d decides: proxy `/storage` too, or show the 8000 URL.
- (F4c) A view-as lives in the server session (key `platform.view_as` = an open audit row id); the SPA must re-read `auth/me` after
  start/stop — `POST` answers the session, not the user. Any sign-in of the operator (another browser too) closes it as `expirou`.
- (F4c) A test that logs in as an operator now fires `CloseViewAsOnSignIn`; a test building a view-as row by hand before a login
  will see it closed.
- (F4d) The SPA shows a logo from `/storage/...` on its OWN host (`toStorageAssetPath`); Vite proxies `/storage` to
  `VITE_API_PROXY_TARGET`. Without `php artisan storage:link` in api.balancia the image 404s and `ALogo` falls back to the text mark — no error.
- (F4d) A live script that opens the back office must set `localStorage['app.balancia:session-hint'] = '1'` (or sign in through the form):
  without the hint the SPA never asks `auth/me` and the QA login-as lands on `/entrar`.
- (F4d) jsdom's `File` does not survive undici's `request.formData()` in an MSW handler (assertion error, the request fails): read the
  multipart body with `request.text()` — the file arrives named `blob`, so assert the field name and the type.
- (F4d) `useFirmBrand` and `usePublicFirm` keep their answer per page load (module state): a Vitest case after another firm reads the kept
  one — a layout spec that needs a different firm goes in its own file (`ThePublicLayout.logo.spec.ts`), or the composable is `reload()`ed.
- (F7) `GET api/health` runs without the session and the firm (`withoutMiddleware` in `api.local.php`): a test that switches
  `database.default` to a broken connection must switch it back BEFORE asserting (`try/finally`) — the test's transaction rolls back on
  the default connection, and a failed assertion first leaves every later test in the process broken.
- (F7) `EnvInventoryTest` scans `config/*.php` for `env('KEY'`, `env("KEY"` and `env(key: 'KEY'`: a new config key fails it until
  `docs/deploy/runbook.md` names it in backticks.
- (F7) In this sandbox a command with `source ~/.nvm/nvm.sh` is refused (worktree isolation); use
  `PATH=/Users/battoni/.nvm/versions/node/v24.19.0/bin:$PATH`. The rtk hook rewrites `npm run lint` / `npx vitest` to `rtk lint` /
  `rtk vitest`; send the rtk form first.
- (F9a) A lead/firm anonymised or offboarded in a live check stays so in the local SQLite: `make fresh-seed` after.
- (F9a) In `ResolveCurrentFirm`, `Auth::guard('web')->logout()` in a test writes `users.remember_token` through the user model
  and failed with "no such column: permissions" (the user carries the computed `permissions` attribute): end a session there by
  invalidating it, not by `logout()`.
- (F9a) `firm:offboard` writes its export with `Storage::disk('local')`: a test fakes `local` first, or the file lands in
  `storage/app/private/offboarding/`.
- (F9b) A Playwright route regex like `/\/leads\/7$/` also matches the PAGE `/equipe/leads/7` and answers the document with JSON
  (the screen never mounts): anchor a back-office mock on `/api/` (`/\/api\/leads\/7$/`).
- (F9b) PrimeVue's `ConfirmPopup` closes on any scroll of its anchor's scroll container (`.main-scroll`), and Playwright's pre-click
  scroll lands after the popup opened — the accept button detaches and the click times out. Use a viewport where the anchor is on
  screen (`e2e/RULES.md`, "A confirm popup is clicked without a scroll").
- (F9b) In a Vitest spec, `vi.stubGlobal('URL', { ...URL, createObjectURL })` drops the class itself and every API call then fails
  (axios builds `new URL`): add `createObjectURL`/`revokeObjectURL` onto `URL` with `Object.assign` instead.
- (F9b) This sandbox refuses Bash calls mixing heredocs or several commands with git; multi-file edits went through a Python script
  in the scratchpad run by path, and `rtk git status` alone.
- (F7b) MySQL sorts a JSON object's keys and keeps auto-increment across `RefreshDatabase`'s rolled-back transactions: a test on a
  JSON value uses `toBeIgnoringKeyOrder` / `assertJsonPathIgnoringKeyOrder`, never `toBe`; never assert an id is `1`. A new index over
  several columns may need an explicit name (`SchemaIdentifierLengthTest`). Prove a schema change with `make test-mysql`.
- (F7b) The MySQL root password is the owner's (same local user as boanerges): pass it through the environment only, never into
  `.env`, docs or state.
## QA
- Layer 1 (tests, full gate, 14/11/2026): 2417 Pest · 1540 Vitest · 234 Playwright, all green (verify's final gate: `make pre-commit` static steps + sanitize + wt-test, then the three suites; Vitest `--maxWorkers=2`).
- Verify review (3 fable-reviewer slices): 16 API findings accepted (P1-A1, P1-A2 part, P2-A3, P2-A4, P2-A5, P2-A6, PE1, PE3, P1-C1, P2-C2, P2-C3, P2-C4, P2-C6, 3 nits), fixed in 6ad129e, 400d16a, 1588a01 (2417 Pest on SQLite and on MySQL 8, all green; SPA slice is the app builder's); rejected: PE2 (cross-firm username/e-mail check is inherent to global identifiers — Auth RULES Known Gap), P2-C5 (read-only cross-module reads are allowed by arcus and declared in the reader's RULES), A45 (EnvInventoryTest checks the runbook; the MySQL proof is `make test-mysql`, owner-run). SPA slice: P1-S1 + P2-S4 in 474124c, P2-S2 + P2-S5 + P2-S6 + the API's `platform.viewAsOffboarded` in 03951de, the roles screen kept to the operator (W118) in the commit carrying this line; rejected: P2-S3 (news source naming — editorial, the owner's call; list in the PR).
- Layer 2 Chrome: rounds 1–2 run; fixes 13dae23 (1.11 QA login host) and the commit carrying this line (1.10 beta fields + beta consent summary). Gate after the fixes: 478 Pest (Auth, QaLogin, Lead, Pipeline, Mail, Platform) · 1542 Vitest · 8 Playwright (`e2e/pipeline`), all green; `make check-api`, `make check-app`, `make sync-mirror-check` clean.
- Layer 2 Chrome: rounds 1–7 run (Guilherme's Chrome, 1440 only — window min 606 px; 390 covered by Playwright where marked); fixes bcd247c (5.21 firm brand kept per host, dropped on logout and on "Sair"; 4.11/4.12 prime→principal pinned, W123), 4ab5397 (5.2 Operador group, landing and Users screen the operator's alone, footer copies dropped, W124) and 5600215 (3.4 first-save toast pinned, not reproduced, W125). Gate: 1552 Vitest (`--maxWorkers=2`) · 90 Playwright (site, brand, navigation, firm-settings, platform, users, roles), all green; no PHP touched (no Pest run); `make check-app`, `make sync-mirror-check` clean. Retest: 3.4, 4.10 pass; 4.11/4.12, 5.21 fixed in 76add80 (a start under another brand is a new lead of that brand, C24, W127) and 16496bb (the brand read outlives the logout's navigation abort, W126); qa-script 5.2 expects the operator's rail by design (AM1). Gate: 2419 Pest · 1554 Vitest (`--maxWorkers=2`) · 71 Playwright (site, brand, diagnostic, platform), all green; `make check-app`, `make sync-mirror-check` clean.
- Layer 2 Chrome final retest (14/11, 18:00): 4.10, 4.11, 4.12, 5.2, 5.21 pass after 76add80 / 16496bb. Human round: owed.
- Balancia brand, step 3 (16/11/2026): Chrome, 4 rounds (root site, root login, console, Franco tenant; light and dark), 4 passed. Pitfall: a new local origin (another port) needs that port in `SANCTUM_STATEFUL_DOMAINS`, and `localStorage['app.balancia:session-hint']='1'` before the QA login-as link, or the guard sends the person to `/entrar` without asking `auth/me`.
- Layer 3 (human, Leonardo, local Valet *.balancia.test, seeders-only SQLite rebuilt 16/11/2026): pending. [Battoni Dev] [Balancia] QA da plataforma e da marca — Leonardo https://claude.ai/artifact/J6i8vCDPWzaBt7i3HVk1UD (13 sections, 251 steps; logo files in ~/Desktop/QA Balancia - logos). Valet wired like production: same-origin `/api` through Vite's proxy (VITE_API_URL=/api, VITE_API_PROXY_TARGET=http://127.0.0.1:8000), host-only cookies (SESSION_DOMAIN=null).
- Layer 3 (human, Leonardo, online demo https://balancia.battoni.dev, DB rebuilt by `make deploy-demo`): pending. [Battoni Dev] [Balancia] QA online da plataforma e da marca — Leonardo https://claude.ai/artifact/7qkq2yfh2CHqGD24f3fjX3 (13 sections, 248 steps; adapted 24/11/2026 from the local doc above, which stays as is). Differences: no QA login-as on the demo (APP_ENV=production), so every switch is "Sair" + the form; 4.22/4.23 read the real booking e-mail in the tester's own inbox instead of the local mail preview; 10.18–10.20 (mail previews) dropped; 7.4 and 8.6 became form-login refusals (battoni at alvorada, reinaldo at alvorada). Logo files rebuilt in ~/Desktop/QA Balancia - logos (+ .zip). Certificate expanded to app., ipe., xyz. and qa-grao.balancia.battoni.dev on 24/11/2026 (all 8 hosts answer with a valid lock). Needs before the round: a fresh `make deploy-demo`.
  collected: rev 550 · 24/11/2026 · 239 passed, 9 problems, 0 not run. Reproduced on the demo in Chrome the same day (dark scheme). Script errors, step text fixed in the doc and qa-script 2.1/2.5: 3.17 (the root site is the expected result), 4.2 (dark scheme paints the logo in the accent, by design), 4.7 (Setor/Regime sit inside step 1 "Sua empresa"; "Perfil" is step 2), 4.14 (a reload starts the diagnostic over: no draft is kept, owner 24/11/2026). Bugs, small track, all three in balancia-5 (PR #15, fix/balancia-5-rnc-4-qa-round-1): 4.17 + 4.18 (A12, dark scheme: `MSlotPicker` selected card `bg-primary-50` and `MBookingConfirmation` `bg-success-50` keep light grounds under `text-heading`/`text-body`, ~1.3:1); 5.19 (A36, `StoreUserRequest` `username.unique` reaches the form in English). Outside the spec, owner 24/11/2026: 8.14, the not-found page gives a signed-in user no "Sair" (A17 itself holds) → fixed in balancia-5 as D32. The same fix tints the report's meeting card and the CNPJ fallback, which had the same dark-mode defect. Open: 5.25 (A37), Bruno's Tuesday on the demo offers 10:00–20:30 (no 11:00), so the saved window closes at 21:00, not 12:00; needs his stored hours read before it is called a bug.
  collected: rev 557 · 30/11/2026 · 242 passed, 6 problems, 0 not run (round 2, retest on the demo rebuilt 25/11/2026 15:49 at 744c139; no new answers but the three flips). 4.17, 4.18, 5.19 now pass. 5.25 closed, not a bug: read-only on the demo DB, Bruno's Tuesday is stored 10:00–12:00, saved 25/11/2026 18:12:55, and Leonardo wrote in Slack that it worked (18:13); the A37 test (`SpecialistHoursTest`) passes on 744c139. His chip still says Problema. The round-1 cause (hours to 21:00) cannot be known: the DB was rebuilt. 8.14: the D32 "Sair" is in the deployed bundle and `NotFoundView` is 6/6, and Leonardo answered "Funcionou" by message on 30/11/2026 (relayed by the owner, taken as 8.14, the only step owed; his chip still says Problema). Round closed, no open bug. 3.17, 4.2, 4.7, 4.14 are round 1's script errors, unchanged. No new IDs.

## Seeded people (password `seeding.password`; `battoni` uses `seeding.superadmin_password`)
- Platform: `battoni` — operador, no firm (since F4a), root only (`localhost:5173`).
- Platform firm `hub` (F1a): `gestao.hub` — gestao, local only (`PlatformManagerSeeder`, F3b2).
- Franco (`franco`, unchanged from rnc-3): `reinaldo` (ceo → `gestao` in F2c), `patricia` (equipe),
  specialists `mariana.toledo`, `carlos.prado`, `juliana.reis`, `rafael.antunes`; partners
  `parceiro.1`…`parceiro.8`.
- Demo firm Alvorada (`alvorada`, invented, local only; full since F3b2): `helena.alvorada` (gestao),
  `equipe.alvorada` (equipe, Lívia Fontana), specialists `bruno.alvorada`, `camila.alvorada`; partners
  `parceiro.alvorada.1`…`parceiro.alvorada.8`.
## Local environment
- API `make serve-api` → http://localhost:8000; SPA `make serve-app` → http://localhost:5173 (root =
  platform firm), http://franco.localhost:5173, http://alvorada.localhost:5173; `make fresh-seed`
  rebuilds `api.balancia/database/database.sqlite`. Main checkout's stack stopped while this worktree serves.
- API `.env` needs `DEFAULT_FIRM_SLUG=hub`, `PLATFORM_NAME`, `PLATFORM_ROOT_DOMAIN=localhost`,
  `REGISTRATION_ENABLED=false` and `SANCTUM_STATEFUL_DOMAINS=localhost:5173,*.localhost:5173` —
  F1a wrote them to `.env.example` AND to this worktree's `api.balancia/.env` (gitignored; AM4). The
  worktree's SQLite was rebuilt (`migrate:fresh --seed`): firms franco, hub (platform), alvorada.
- Mail goes to `api.balancia/storage/logs/laravel.log` (`MAIL_MAILER=log`).
- A firm's logo needs `php artisan storage:link` in `api.balancia` (done in this worktree, F4d; `public/storage` is gitignored): the SPA asks
  `/storage/...` on the firm's host and Vite proxies it beside `/api` to the same target.
## Away run
Stop at: draft PR after verify · Reviewer: fable-reviewer (#fable session) · Chrome QA: on
Started: 2026-11-13 23:58
Ended: 2026-11-14 18:05 — done (verified; draft PR #5 → ready)
00:00 F1a started, attempt 1
F1a done
23:39 F1b started, attempt 1
F1b done
00:02 F2a started, attempt 1
F2a done
00:25 F2b started, attempt 1
F2b done
02:08 F2c1 started, attempt 1
F2c1 done
04:32 F2c2 started, attempt 1
F2c2 done
08:15 F3a started, attempt 1
F3a done
08:38 F3b1 started, attempt 1
F3b1 done
08:53 F3b2 started, attempt 1
F3b2 done
09:08 F3c started, attempt 1
F3c done
09:45 F4a started, attempt 1
F4a done
10:08 F4b started, attempt 1
F4b done
10:38 F6a started, attempt 1
F6a done
10:52 F6b started, attempt 1
F6b done
11:27 F5a started, attempt 1
F5a done
11:57 F5b started, attempt 1
F5b done
12:32 F4c started, attempt 1
F4c done
12:51 F4d started, attempt 1
F4d done
13:28 F7 started, attempt 1
F7 done
13:50 F9a started, attempt 1
F9a done
14:12 F9b started, attempt 1
F9b done
14:41 F7b started, attempt 1
F7b done
## Decided while you were away
- W1 plan: proposal.html skipped in away mode (spec D27; to reverse: `/battoni-new-proposal rnc-4 final`).
- W2 plan: the owner's phases are split into 17 builder phases with his labels kept (spec D28); his
  "F4b logo + view-as" is F4c/F4d because the console itself needed F4a (API) + F4b (SPA) (to reverse: n/a).
- W3 plan: human QA round off; Chrome rounds by role only (plan.md → QA; to reverse: `/battoni-new-qa-session rnc-4`).
- W4 F1a: AM4's "an unlisted origin returns 401" cannot hold — the API never runs Sanctum's
  stateful middleware (the api group starts the session; guard `web`), so the stateful list gates
  nothing. Not the "wildcard fails" stop: the list carries `*.localhost:5173` and the positive half
  holds (login on `franco.localhost:5173` then `auth/me` 200). `StatefulHostTest` asserts instead that
  CORS never grants an unlisted origin. To reverse: put `EnsureFrontendRequestsAreStateful` in the
  api group and give every test an Origin.
- W5 F1a: `UserFactory` defaults `firm_id` to the default firm (creating it) — AM1 + AM2 broke 105
  existing tests whose users had no firm; the alternative (a global `hub` row in every test) moved
  Franco's tests to the platform firm. To reverse: `'firm_id' => null` in the factory and give each
  test an explicit firm.
- W6 F1a: registration closed by a 404 middleware on routes that stay registered, not by not
  registering them (spec C1). To reverse: conditional `Route::post`.
- W7 F1a: QA login-as reads the firm from `X-Firm`, else the Host — a browser navigation sends no
  header (spec C2). To reverse: header only.
- W8 F1a: `POST auth/users` stamps the current firm (spec C3), pulled forward from F5a. To reverse: n/a.
- W9 F1a: a firm-less signed-in person sending ANY `X-Firm` gets 403 `firms.mismatch` (R5's "never
  falls through to the header", read with AM1). To reverse: ignore the header for a firm-less session.
- W10 F1b: funnel events on a firm host go by keepalive `fetch` with `X-Firm`, not the beacon (no
  headers on a beacon; spec C4). To reverse: beacon everywhere plus a firm field in the body.
- W11 F1b: the firm-not-found page is swapped in by `TheRouteGuard` (no route, the address stays), and
  the route renders while the firm answer is pending — a missing firm then replaces it. To reverse:
  hold the slot until `public/firm` answers (one round-trip on every hard navigation).
- W12 F1b: AM3's live check ran as HTTP calls through Vite's proxy with a cookie jar per host, not in
  Chrome (Chrome rounds are verify's, plan.md → QA); API on 8001 (Pitfalls). To reverse: n/a.
- W13 F1b: `seedAuthSession` answers `public/firm` with Franco by default — 8 back-office e2e tests
  that count console errors went red on the refused boot read. To reverse: mock it in each spec.
- W14 F2a: Franco's consent v1 is its rnc-1 sentence with `{escritorio}` where "Franco" was, filled
  with the full name — the main brand now reads "Autorizo a Franco Contabilidade…", Express/Prime
  unchanged (spec C5). A literal sentence would drop the sub-brand's name. To reverse: fill the main
  brand with `short_name`, or seed the literal sentence.
- W15 F2a: queued mails carry a `MailBrand` value object in their DTO, not a firm id resolved at
  render with `withoutGlobalScope` (plan text) — the values-not-models pattern AM6 already set; the
  worker resolves nothing. To reverse: carry `firmId` and resolve it in the composer.
- W16 F2a: e-mail links (report, briefing, footer) go to the firm's own host `<slug>.<root>` (spec
  C6) — a root link opened the platform firm, where the lead is absent. To reverse:
  `config('balancia.frontend_url')` in `MailBrand::siteUrlOf`.
- W17 F2a: Franco's `tagline` seeded null (the site keeps its own kicker and footer line, which one
  `tagline` would replace both of); its `proof` is the landing's four points, identical on screen. To
  reverse: a `tagline` in `FirmSeeder`.
- W18 F2a: under a sub-brand `logo_url` is null and the e-mail shows the initial tile, not the firm's
  logo — the brand has no logo and the firm's would contradict its name. To reverse: drop the
  `! $brand` guard in `PublicFirmResource` and `MailBrand::fromFirm`.
- W19 F2a: a firm with no consent version gets v1 from the platform default lazily on first need, as
  a safety net beside the seeders and `firm:create` (F3b1). To reverse: answer without consent words
  (or 409) until a version exists.
- W20 F2b: the host firm's read is its own composable (`useFirmBrand`, no `X-Brand`), and
  `usePublicFirm` reuses its answer on the main brand — the plan's single "boot fetch" read under a
  sub-brand would have put Express's colours on the back office. To reverse: one read carrying
  `X-Brand` for both layouts.
- W21 F2b: the "logo text" test is `MNavbarBrand.spec.ts`, not `TheLayout.spec.ts` — the rail's block
  is a new molecule shared by rail and drawer, and `TheLayout` stubs the navbar. To reverse: render
  the name in `TheLayout` itself.
- W22 F2b: off public pages `document.title` is `platform.name` alone; a public page keeps `useSeo`'s
  "page · firm". `index.html` reads "Carregando…" until then. To reverse: "firm · platform" in the
  back office.
- W23 F2b: `brandPalette`'s 400 is lightened until it reads on the dark canvas and panel (spec C7) —
  `celer-button-link-primary` measured 4.29:1 on Franco's runtime row. To reverse: the plain mix and
  a back-office override of the dark link.
- W24 F2c1: identifiers that only spell the old name are kept — `RoleSeeder::CEO_EXTRA_KEYS`,
  `BriefingRepository::CEO_ROLE`/`findActiveCeosOfFirm`, PHP `$ceo` variables, the test helpers'
  `$this->ceo` — AM6 limits the script to the slug, routes and keys, and a blind `ceo` → `gestao` over
  identifiers reaches past them. Prose naming the SLUG in comments and RULES.md moved with it. To
  reverse: rename the identifiers in F2c2.
- W25 F2c1: the old paths `/reinaldo/*` and `/ceo/*` are dropped with no redirect (A13 asks "not
  found"); a bookmark to `/reinaldo` lands on Not Found. To reverse: redirect routes from the old paths.
- W26 F2c2: the host firm's placeholders are `{firmShort}` / `{firmName}`, not `{firm}` (spec C8) —
  `{firm}` was the portal's and letter's own parameter. To reverse: rename those first.
- W27 F2c2: `?marca=principal` or the host firm's slug drops the sub-brand (spec C9). To reverse:
  `BRAND_QUERY.main = 'franco'`.
- W28 F2c2: a firm with no `proof` shows no proof strip (spec C10). To reverse: generic i18n fallback.
- W29 F2c2: the screens that drew `ALogo`'s default name draw `MFirmLogo` (a molecule reading
  `useFirmBrand`, like `MNavbarBrand`) rather than each passing the firm. To reverse: a prop per screen.
- W30 F2c2: `RoleSeeder` keeps `firstOrCreate`, so a database seeded before keeps "CEO"/"Reinaldo" labels
  until `make fresh-seed`; W24's identifiers (`CEO_EXTRA_KEYS`, `$ceo`) still kept. To reverse:
  `updateOrCreate` on name/description.
- W31 F2c2: the footer's credentials line (Franco's certifications) stays static copy — it names no
  tenant; recorded as a Site Known Gap for the console phases. To reverse: a firm field now.
- W32 F3a: `FirmFactory` defaults `modules` to every key (the model's default stays none) — with an
  empty default every existing test of a gated route would have needed its firm's modules set.
  To reverse: drop the factory default and give each test its modules.
- W33 F3a: the plan's `FirmModules::FRANCO_ONLY` is `OPERATOR_ONLY` — the names guard (F2c2) refuses a
  tenant's name in `app/`, and R18 frames `channel` as the operator's to set. To reverse: rename.
- W34 F3a: `auth/me`'s `firm.modules` lists the opt-in keys only (core is always on, never listed); the
  brand summary is flat (`short_name`, `logo_text`, `logo_url`, `brand_primary`, `brand_accent`,
  `is_platform`, like `public/firm`); `view_as` is `{slug, name}` or null. A19 is proven on
  `FirmModulesService` (unit) — no route writes modules before F4a's console. To reverse: list core too.
- W35 F3a: without `portfolio` the briefing keeps its pipeline counts and nulls only the fee ranges;
  `contracts` has no briefing action to drop (spec C11). To reverse: `pipeline: null`.
- W36 F3a: a gated route answers 404 `modules.disabled` (not a bare 404) and the module check runs
  after `auth` and the key. To reverse: put `module:` first, or answer `notFound` with no key.
- W37 F3a: with `brands` off every `X-Brand` is unknown (404 `brands.notFound`; the beacon falls back)
  (spec C12). To reverse: ignore the header.
- W38 F3a: the client timeline (`clients/{id}/events`, under `fiscal.read`) and the lead detail's
  partner matches and referral are gated by their owner — `portfolio` and `partners` — not by the screen
  that calls them; F3c must stop the lead detail asking for matches without `partners`. To reverse:
  `module:fiscal` on the timeline, leave the lead routes ungated.
- W39 F3b1: a command line has no operator, so `firm:create` writes the modules with the NEW MANAGER as
  `FirmModulesService::set`'s actor (`briefing` is not operator-only); the console (F4a) passes its
  operator. To reverse: a system actor, or an operator-only check that skips the CLI.
- W40 F3b1: `--email` is optional and becomes the firm's mailbox too; the manager's first/last name
  come from the username (`helena.acme` → Helena / Acme); a new firm's hours are weekdays 09–18 (the
  platform firm's); the password is 16 letters and digits (`Str::password` without symbols, so it
  copies from a terminal). To reverse: require `--email`, add `--manager-name`, symbols on.
- W41 F3b1: the six default sector pages moved to Content's `Helpers/DefaultSectorPages`, and the
  specialist hours to Booking's `SpecialistService` — the provisioner writes other modules' tables
  only through their services (arcus rule), and `SectorPageSeeder` / `SpecialistSeeder` now use the
  same paths (rows unchanged). Refusal keys: new `firms.slugInvalid` / `slugReserved` / `slugTaken` /
  `nameRequired`, `users.form.usernameRequired` / `emailInvalid` / `emailTaken`, reused
  `users.form.usernameTaken`; the SPA locales get them with F4a's console. To reverse: inline writes.
- W42 F3b2: the demo seeders loop the seeded firms through one trait (`SeedsEachDemoFirm`) and Alvorada
  reuses Franco's invented lists — board names shifted 13, portfolio and contracts from seeds +100
  (320 clients, its landing's "300+"), the same eight "(exemplo)" partners and ten notes — rather than
  lists of its own. To reverse: per-firm constant lists in each seeder.
- W43 F3b2: `gestao.hub` lives in a new local-only `PlatformManagerSeeder`, not `LocalUsersSeeder` (which
  runs under `testing` and would grow `SeedShapeTest`'s exact list, AM7). To reverse: move it there and
  add it to that list.
- W44 F3b2: in Alvorada the knowledge base's people are stand-ins by role — Helena edits, the first team
  member asks, Bruno/Camila review and answer in turn for Franco's four specialists; `equipe.alvorada`
  is "Lívia Fontana". To reverse: name Alvorada's people in `AssistantNoteSeeder`.
- W45 F3b2: F3b's "`make fresh-seed` prints the people" is not added — the seed prints its seeders and
  NfeSeeder's per-firm counts; the people stay in this file's table. To reverse: a summary line at the
  end of `seeders.local.php`.
- W46 F3b2: AM3's moved check ran as HTTP calls through Vite's proxy with a cookie jar per host (as
  W12), API on 8001; Chrome rounds stay verify's. To reverse: n/a.
- W47 F3c: `public/firm` answers the firm's whole opt-in list (`modules`, as `auth/me`), not a
  `has_chat` flag — the public site may need `brands` or `partners` next, and which modules a firm has is
  no secret worth a second shape (spec C13). To reverse: a flag per public need.
- W48 F3c: the sign-in answers (`auth/login`, `auth/phone/verify`) carry `firm` and `platform` like
  `auth/me` (spec C13) — without them the rail after a fresh login had no modules until a reload. To
  reverse: a `fetchMe()` after every sign-in in the SPA.
- W49 F3c: `meta.module` is set in `routes.local.ts` (`ofModule`) for whole route sets, not in each
  module's route files (plan text) — one place shows the split, and a route file stays plain data. To
  reverse: a `meta.module` on each route record.
- W50 F3c: `/gestao` (`/management`) lands on the metrics while `briefing` is off, through
  `meta.moduleFallback` on the redirect routes, instead of not-found (spec C14). To reverse: drop the meta.
- W51 F3c: the rail is filtered in `navItems.local.ts` (LOCAL), not in the synced `TheNavbar`'s
  `isVisibleNavItem`; the portal entry is `partners`', repricing `portfolio`'s. Without `partners` the Radar
  draws no batch column and the Contracts no legal referral and no "enviados ao jurídico" tile (W38's lead
  routing gone too). To reverse: a `module` field on the core `NavItem` and a TheNavbar check.
- W52 F3c: A24's live check ran as HTTP calls on the worktree API (8001) plus a Playwright spec on a mocked
  session for the rail and the not-found screen; Chrome rounds stay verify's (as W12, W46). To reverse: n/a.
- W53 F4a: the console's routes need the key AND the firm-less `operador` (`EnsurePlatformOperator`), and
  `RoleService` refuses `platform.*` to any other role — the plan named only the keys; with the key alone a
  per-user override or a firm-placed `operador` would open the console. To reverse: drop `platform.operator`
  from the routes and `refuseOperatorOnlyKeys`.
- W54 F4a: `POST platform/firms/{id}/manager` creates OR resets by username — the firm's own `gestao` is reset
  (sessions ended, 200), a free username is created there (201), any other account (another firm's, or a member
  here who is not the manager) is 422 `users.form.usernameTaken` and untouched. To reverse: two routes, or
  reset any account of the firm.
- W55 F4a: the default consent must contain `{escritorio}` (422 `platform.consentPlaceholderMissing`, ≤ 1000
  characters) — spec C15. To reverse: drop `namesTheFirm` from `UpdateConsentDefaultRequest`.
- W56 F4a: the live check ran as HTTP calls on the worktree API (8001) with a cookie jar, not in Chrome — no
  screen in this phase; Chrome rounds stay verify's (as W12, W46, W52). To reverse: n/a.
- W57 F4b: one `MAddEditFirmForm` with two modes — create asks only what `POST platform/firms` takes (name,
  slug with its address preview, manager username, optional e-mail) and the look is edited from the row after;
  the new firm joins the list at once while the dialog keeps the one-time password on screen. The plan listed
  look fields on the same form; the API's create takes none. To reverse: a create that chains a `PATCH`.
- W58 F4b: the manager login is a form molecule `MFirmManagerForm` in `MMainDialog` (plan: `MManagerLoginDialog`),
  per celer-07's form contract; the password component `MOneTimePassword` is shared with the create. To reverse:
  rename.
- W59 F4b: the operator's landing is `HomeView` replacing itself with the console when `platform.is_operator`, no
  `firm` AND the key `platform.firms` — the key guards against a redirect loop if the console were refused. To
  reverse: drop the key from the check.
- W60 F4b: the live check ran as HTTP calls on the worktree API (8001) with a cookie jar, plus the A30 Playwright
  spec on a mocked API; Chrome rounds stay verify's (as W56). To reverse: n/a.
- W61 F6a: a `GET public/beta-signups/consent` (`{text, version}`, platform firm only) was added beside the POST —
  F6b's form shows "the API's text" before any lead exists, and the diagnostic's way (`PublicLeadResource`) needs a
  lead. The POST answers `{company, channel}` (an allow-list for the success state). To reverse: drop the GET and
  put the words in `public/firm` for the platform firm.
- W62 F6a: "hub's users with `leads.read`" is read as `TeamNotifier`'s team — active `equipe` and `gestao`, the two
  roles granted `leads.read` — for both bell and e-mail (`TeamNotifier::mailTeam`, one copy per member); a per-user
  `leads.read` override and the firm-less operator are not rung. To reverse: query users by effective permission.
- W63 F6a: a tenant gets 404 from a new `platform.firm` middleware BEFORE the body is validated (a firm host never
  sees a 422 that betrays the route), and `BetaSignupService` refuses again. The throttle runs first, so a tenant's
  calls count too. To reverse: the service's null alone (a tenant would then get 422 on a bad body).
- W64 F6a: the beta lead's timeline gets the existing `contato.capturado` `{consent}` line (no new event type the
  SPA would have to learn); its token is born expired like a portfolio lead's; `source`/`medium` are optional
  from the site (default `direto`), as on the diagnostic. To reverse: a `beta.inscricao` event type.
- W65 F6a: the form's fields are fixed as `company, name, role, email, phone, city, uf, clients_band, message?`
  with four clients bands (`ate_100`, `de_101_a_300`, `de_301_a_1000`, `acima_1000`) and UF from the 27 units; phone
  required (normalised to `55…`), message ≤ 1000. To reverse: change `BetaSignupRequest`/`BetaClientsBand`.
- W66 F6a: the consent stored and shown is the platform firm's current version as R29 says — today the generic
  partner-introduction sentence, which reads oddly for a beta; the operator rewrites it in the console (F4a) and a
  new version applies. Not a hard stop. To reverse: a beta-specific consent text (spec change).
- W67 F6a: the live check ran as HTTP calls on the worktree API (8001), no screen in this phase; Chrome rounds stay
  verify's (as W56). To reverse: n/a.
- W68 F6b: the `/` route picks its view from the host firm's `is_platform` (the boot read) in a lazy loader
  (`loadHomeView`), instead of the plan's "picked by the public layout"; the layout follows the same flag for its nav, CTA
  and footer (`useProductSite`). A firm that could not be read gets the firm landing (an outage must not turn a firm's
  site into the product's). To reverse: one view at `/` switching inside `ThePublicLayout`.
- W69 F6b: R28's "the diagnostic never shows at the root" is a `beforeEnter` (`firmSiteOnly`) on `/diagnostico` and on
  `/reforma/:slug` (a firm's sector pages), landing on `/`; `/relatorio/:token` stays open (it is reached by a token in an
  e-mail). To reverse: drop the `beforeEnter`s.
- W70 F6b: the landing gained an `OProductUrgency` organism (three dated facts, the law, the day checked, the CBS's
  requested delay as news) beside the plan's five; the module menu leaves out `channel` (one network's, operator-only);
  the demo link opens in a new tab. To reverse: fold the facts into the hero; add `channel` to `PRODUCT_OPT_IN_MODULES`.
- W71 F6b: W66 fixed — `PlatformFirmSeeder` writes hub's consent v2 = `BETA_CONSENT` ("Autorizo a equipe do {escritorio}
  a entrar em contato comigo e com o meu escritório … sobre o programa beta … conforme a LGPD"), only while hub is still at
  version 1, so a re-seed never stacks a version on the operator's own words; the platform default (what new firms copy)
  is untouched. To reverse: drop the block; the operator writes the words in the console.
- W72 F6b: on a 422 the beta form shows its own per-field sentence for each field the API names, never the API's message
  (the API answers in its own locale and prose); a 429 says to wait a minute; other failures say to try again. To reverse:
  show `errors.<field>[0]` through `translateError`.
- W73 F6b: the live check ran as HTTP calls on the worktree API (8001) with cookie jars — consent v2, signup 201, the lead
  on `gestao.hub`'s board with channel `beta`, not on `reinaldo`'s; `helena.alvorada`'s login hit the login throttle (429)
  after the run's earlier logins, so alvorada's board was not read live (firm scoping is Pest-proven since F1a). The
  Chrome rounds (QA round 1) stay verify's (as W56). To reverse: n/a.
- W74 F6b: `e2e/product/landing.spec.ts` was written after the components, so it was not seen red before the code; its
  contrast sweep was proven by a mutation instead (hero lede in `text-muted` → 1.21:1, red). The Vitest and Pest files
  were red first. To reverse: n/a.
- W75 F5a: the credentials line (W31) is a nullable `firms.credentials` string, answered by `public/firm` and edited by the manager
  in `PATCH firm/settings` (not the operator's look form); Franco's line comes from `FirmSeeder::CREDENTIALS`, every other firm starts
  with none and its footer drops the "Credenciais" block; the product site shows none. The line is the firm's own words in one
  language — the English site prints it as written (spec C16). To reverse: a look field in the console, or keep a static fallback.
- W76 F5a: a firm member can never give `operador` or `parceiro`, even holding every key of the role (`Rules\TeamRole`, 422
  `users.form.roleNotAssignable`), on create AND update — AM2 named only `operador`; a partner login is the partner screen's, made
  with its partner. Only the firm-less operator passes. To reverse: drop `TeamRole` and rely on `AssignableRole`'s key cap.
- W77 F5a: the manager gets `users.read|create|update|archive|reset_password` but NOT `users.delete` (deactivate is R31's word) and
  not `users.search` (no route uses it). To reverse: add the keys to `RoleSeeder::GESTAO_FIRM_KEYS`.
- W78 F5a: "a newly flagged specialist starts on the firm's hours" — flagging (create or `PATCH is_specialist: true`) makes the row
  through `SpecialistService::startOnFirmHours`; a person who already had a row keeps its hours. Switching the flag off keeps the row
  and hides the person from the agenda and the hours list (bookable = flagged), so its hours and past meetings survive (spec C17).
  A `GET specialists` list was added beside the plan's `GET/PUT specialists/{id}/hours` (the hours screen needs the people). To
  reverse: delete the row on unflag; drop the list.
- W79 F5a: a new consent text must hold `{escritorio}` (422 `leads.consentPlaceholderMissing`, ≤ 1000) like the platform default
  (C15); the history answers the stored words unfilled (the SPA previews them) with `author {id, name}` or null. To reverse: accept
  any non-empty text.
- W80 F5a: the live check ran as HTTP calls on the worktree API (8001) with a cookie jar — no screen in this phase; Chrome rounds stay
  verify's (as W56). To reverse: n/a.
- W81 F5b: a team login's password (new or reset) is drawn in the browser — 16 letters and digits without look-alikes from
  `crypto.getRandomValues` (`useOneTimePassword`) — sent once and shown once with `MOneTimePassword`; `auth/users` takes the password
  from the caller and F5a added no generate route. The reset sends the password alone. To reverse: a server-side generate route that
  answers the password, as the console's manager login does.
- W82 F5b: the live check ran as HTTP calls on the worktree API (8001) with a cookie jar, plus the A40 Playwright spec on a mocked API;
  the Chrome rounds (QA round 3) stay verify's (as W56). The plan's "a new diagnostic stores v2, an old lead keeps v1" is F5a's Pest
  (A38), not re-run live. To reverse: n/a.
- W83 F5b: the four settings screens are the last children of "Gestão" in the rail, all behind `firm.settings` (the team's route asks
  `users.read` like its API; inside it each `users.*` key hides its own button); the role is two radio choices (Equipe, Gestão) read from
  `auth/roles` by slug, not a select; the consent form also refuses saving the current version's exact words. To reverse: a separate
  "Escritório" group; a select; allow an identical version.
- W84 F4c: view-as and the logo ride `platform.firms` (no new key) behind the same two locks as the console (`platform.operator`) —
  the plan named no key, and the operator-only person check is what keeps them the operator's. To reverse: a `platform.view_as` key
  in Auth's permission groups, refused to other roles by `RoleService`.
- W85 F4c: `DELETE platform/view-as` with nothing active answers 200 `data: null` (idempotent), not 404 — a second "Sair", or a view-as
  a sign-in elsewhere already closed, is not an error for the banner. Nested start is 409 `platform.viewAsActive`, the platform firm 422
  `platform.viewAsPlatformFirm`, each with a `code`. To reverse: 404 on an empty stop.
- W86 F4c: the audit row also keeps the IP (`ip_address`, the request's direct peer), beyond the plan's columns, as the brief asked
  (spec C18); behind the deploy's proxy it needs trusted proxies (Platform Known Gap, F7). To reverse: drop the column.
- W87 F4c: "close stale on sign-in" is a listener on Laravel's `Login` event (every door: password, phone code, QA login-as), not a call
  in `AuthService`, and it closes ALL of the person's open rows — so signing in from another browser ends a view-as left open there.
  To reverse: call `ViewAsService::closeLeftOpen` from each sign-in service and close only rows older than the session lifetime.
- W88 F4c: the session holds the audit row's id, not the firm's, and `ViewAsFirm` (Firm) delegates to Platform's `ViewAsService::current`
  (memoised per request) — closing the row ends the view-as wherever the session lives, and a leaked key points at a row that is not
  the holder's. The logo writer is Firm's `FirmLogoService` (Platform writes no firm). To reverse: store the firm id in the session.
- W89 F4d: the F4c gap "proxy `/storage` or show the 8000 URL" took the proxy: Vite proxies `/storage` beside `/api` to the same target
  (local, test mode, preview) and the SPA rewrites `logo_url` to a path on its own host (`toStorageAssetPath`), so the logo loads on every
  firm host and in production through the vhost (AM10). The API keeps answering `APP_URL/storage/...`. To reverse: drop the rewrite and
  show the API's URL as it comes.
- W90 F4d: the logo is saved on its own button ("Enviar logo") inside the look dialog, not with the look's "Salvar" — the upload is a
  multipart call to its own route and its answer replaces the row without closing the dialog or losing unsaved look fields. A "Remover
  logo" uses F4c's `DELETE`. The SPA refuses non-PNG/JPEG/WebP and > 512 KB before sending; the 1024 px sides stay the API's. To reverse:
  send the file with "Salvar".
- W91 F4d: the banner is mounted by `TheLocalOverlays.local.vue` (TheLayout's LOCAL slot) and placed in flow at the top of the content
  column (`order-first`), not `position: fixed` — it never covers a row and needs no sync edit of `TheLayout`. "Acessar como suporte" lands
  on Home (which no longer bounces the operator to the console while `view_as` is set); "Sair" returns to the console; both read `auth/me`
  and reload the host brand, so the back office wears the viewed firm's palette and logo. To reverse: a fixed bar and stay on the console.
- W92 F4d: the view-as log screen is `/plataforma/acessos` (+ `/platform/view-as-log`) on `platform.firms` (the API's key, W84), with a rail
  entry "Acessos de suporte" under "Plataforma", 25 a page. To reverse: a tab on the firms screen.
- W93 F4d: during a view-as the rail offers only the viewed firm's core screens — `auth/me` keeps `firm` null for the operator and `view_as`
  carries slug and name only, so `hasModule` answers none. Left as a Known Gap in app Platform `RULES.md` (the fix is an API field,
  `view_as.modules`, outside an SPA phase). To reverse: add `modules` to `view_as` in Auth's `UserResource` and read it in `hasModule`.
- W94 F4d: the live check ran in headless Chromium (Playwright, a scratch script) against the worktree API on 8001 behind Vite on 5173,
  signing in by QA login-as with the session hint set; the Chrome rounds (QA round 5) stay verify's (as W56). To reverse: n/a.
- W95 F7: MySQL 8 not run (R36) — `mysql -uroot` without a password is refused (`ERROR 1045`, as rnc-1's W1) and no password was tried;
  the full Pest ran on SQLite in memory (2354). `docs/deploy/runbook.md` → "Database" gives the owner the exact commands (create
  `balancia_test` + `balancia`, `DB_*` in the shell over phpunit.xml's unforced `<env>`, `make fresh-seed` with `.env` on MySQL). To reverse: run them
  and write the count there. **Retired by F7b (W112):** it held only because the password was unknown; the owner gave it and the suite
  and seed ran on MySQL 8.
- W96 F7: F4d's W93 closed — `auth/me`'s `platform.view_as` carries the viewed firm's opt-in `modules` (`FirmModules::enabled`), and the
  User store's `hasModule` reads them while a view-as is set (else the person's firm's); `firm` stays null for the operator. The app
  Platform Known Gap is retired with its reason. To reverse: drop the field and the store's first branch.
- W97 F7: `GET api/health` answers in the `ApiResponse` envelope — `{data: {status: ok, db: ok}}`, 503 `{data: {status: down, db: down}}`
  — and runs without `StartSession`, `EnsureAccountActive` and `ResolveCurrentFirm` (each reads the database in production; the probe
  must say "down", not 500). The controller does its `select 1` with no service/repository. To reverse: a bare JSON body.
- W98 F7: trusted proxies come from `config/trustedproxy.php` → `env('TRUSTED_PROXIES')` (Laravel's global `TrustProxies` reads that key),
  unset = none trusted; not `$middleware->trustProxies(at: env(...))` in `bootstrap/app.php`, since `env()` outside config is null under
  `config:cache`. To reverse: set the list in `bootstrap/app.php`.
- W99 F7: the runbook's web server is Nginx, one server block for `<root>` and `*.<root>`: SPA `dist/` as root with a history fallback,
  `^~ /api/` to PHP-FPM with the API's `index.php`, `^~ /storage/` by `alias` to `storage/app/public/` (AM10); the production domain,
  the mail domain and the host stay `<root>`/owner's choice ("Open before go-live"). To reverse: n/a (a document).
- W100 F7: A46's sweep check finds rnc-4's routes by the locks rnc-4 introduced (`permission:platform.firms`, `permission:platform.consent`,
  `permission:firm.settings`, `platform.firm`) and fails when one is missing from `Phase4AccessTest`'s list; every listed route must be
  registered and classified. `GET health` is listed (its proof is `HealthTest`). To reverse: a hand-kept list only.
- W101 F9a: a lead's export and anonymisation sit behind `leads.update` AND `firm.settings` (two `permission:` middlewares) — the
  manager's existing key, no new `leads.privacy` key; the team holds the first only and gets 403. To reverse: a new key in
  `permission-groups.local.php` granted to `gestao`.
- W102 F9a: `firm:offboard` exports (firm, logins without password, every lead with consents and timeline) to
  `offboarding/<slug>-<time>.json` on the private `local` disk, then anonymises every lead and writes `firms.offboarded_at` in one
  transaction; `--confirm` required; the platform firm, an unknown slug and an already closed firm refused. Other modules' rows
  (partners, clients, referrals, NF-e, notes) are not wiped — Firm Known Gap. Spec C20. To reverse: close only, no anonymisation.
- W103 F9a: anonymise wipes, beyond A48's name/e-mail/phone/CNPJ, the company, `visitor_uuid`, `lost_reason`, the report link and
  the team's free text on the timeline, and replaces the diagnostic token by an expired one; idempotent. Spec C19. To reverse: A48's four only.
- W104 F9a: `GET public/privacy` answers stable keys (`collected`, `retention`, `sharing`) and names (controller = the firm,
  operator = `platform.name`, requests = the firm's mailbox and phone) — the notice's prose stays in F9b's template. To reverse:
  prose from the API.
- W105 F9a: the live check ran on the API alone (8001, Python urllib with a cookie jar); no SPA change, so no browser. To reverse: n/a.
- W106 F9b: `/privacidade` answers at the root too (no `firmSiteOnly`), and the footer links to it there: the beta form keeps a firm's
  contact under the platform's consent, so the platform is a controller with a notice of its own; with `is_platform` the page names it
  controller and drops the operator line. Spec C21. To reverse: `beforeEnter: firmSiteOnly` and hide the footer link on the product site.
- W107 F9b: the diagnostic's privacy link sits under the consent, outside its `<label>` (following it never ticks the box), and opens in
  a new tab (`target="_blank"`): the diagnostic's token lives only in the page, so leaving it would start the visitor over. To reverse:
  same-tab link.
- W108 F9b: "Anonimizar" asks in a `ConfirmPopup` (celer-07: a yes/no destructive action is a popup, not an `MMainDialog`) whose message
  says it cannot be undone; after it, "Anonimizar" is gone, "Exportar dados" stays (the export of what is left), and "Dados anonimizados
  em …" shows to every reader of the lead, not only the manager. The panel is "Dados do lead (LGPD)" in the detail's side column. To
  reverse: an `MMainDialog` confirmation; the notice for managers only.
- W109 F9b: no live check against the real API and no browser on 5173: the two endpoints were proven live in F9a (W105) and the SPA side by
  the two new e2e files with the API mocked; the Chrome rounds stay verify's (as W56, W94). To reverse: run QA round 6 now.
- W110 F9b: the API's 403 `firms.offboarded` gets its sentence (`firms.offboarded` in both locales) and no handler of its own — the API has
  already invalidated the session, so the next call is a 401 and the existing handler takes the person to the login screen. To reverse:
  treat it like `firms.mismatch` in `errorHandler`.
- W111 F9b: the export downloads as `lead-<id>-dados.json`, the API's `data` as it came, indented (2 spaces), built in the browser from the
  JSON answer (no file endpoint). To reverse: a `Content-Disposition` download from the API.
- W112 F7b: MySQL 8 proven (retires W95) — schema + local seed clean, full Pest 2399 green on MySQL as on SQLite. JSON key order is
  treated as no contract: MySQL's re-ordering is absorbed in the tests (`toBeIgnoringKeyOrder`), not by turning JSON columns into
  text; `client_contracts`' unique is named `client_contracts_period_unique`; `make test-mysql` lives in `Makefile.local` (the sync
  never touches it) and reads the password from the environment. No MySQL-vs-SQLite difference left open, so no Known Gap. To
  reverse: n/a (a proof); JSON columns to `text` if key order ever becomes part of a contract.
- W113 verify P2-A3: a view-as start on an offboarded firm is 422 `platform.viewAsOffboarded` (code `view_as_offboarded`), like the
  platform firm's 422 — the console lists the firm, so "not found" would lie; an open view-as whose firm is offboarded mid-visit falls
  back to the platform firm. The SPA needs the new key in `PLATFORM_ERROR_KEYS` and both locales (app builder). Spec C23. To reverse:
  404 `firms.notFound`.
- W114 verify P2-A4: `auth/login` is resolved as a visitor's request over any live session (host's `X-Firm`, else the default firm),
  and the login ends the session's view-as as `logout` BEFORE checking the password — a failed sign-in still ends it, since the person
  chose to replace the session. To reverse: end it only after a successful `authenticate`.
- W115 verify P1-A2: an offboarded firm's logins are anonymised in place, never deleted (timeline authors and audit rows still point at
  them): name "Pessoa removida", username `desligado.<id>`, e-mail/phone/CPF/birth date null, a random 64-character password,
  inactive, sessions ended. Spec C22. To reverse: deactivate only (C20 as it was).
- W116 verify P2-C2: the one demo guard allows `local` AND `testing` (the Pest suite seeds Franco's demo data); `BrandSeeder` and
  `ChannelSeeder` joined it so the runbook's "nothing invented outside local" is true for every demo seeder. To reverse: per-seeder
  `production` checks.
- W117 verify PE1: role writes need `platform.operator` on top of `permissions.update`. No spec change — `RoleSeeder` already keeps the
  roles screen (`permissions.*`) the operator's; the route now enforces it. Tests write roles as `platformOperatorWithPermissions`.
  To reverse: drop the alias from `$rolesWrite`.
- W118 verify (SPA): the API keeps role writes to the operator (W117), but the rail's operator group opens on `users.read`, which the
  manager holds, and a key can be granted to a firm role. The roles routes now declare `meta.role: 'operador'` (`attachAuthGuard` checks
  it with `meta.permission`) and the rail's link carries `role: 'operador'`. The synced settings block's "Perfis" link still gates on the
  key alone (a Known Gap in `RolesAndPermissions/RULES.md`: a role slug in a synced file). No spec change — D25 already keeps roles off
  the manager. To reverse: drop `role` from the two route metas and the nav item.
- W119 verify P1-S1: found while testing the escape — an EMPTY firm name prints its linked key (`firm.short`) because vue-i18n's
  `linked()` treats an empty result as unresolved; only before the firm first answers, with no stored answer. Not fixed (an invisible
  placeholder would leak into titles and copied text); Known Gap in `locales/RULES.md`. To reverse: n/a.
- W120 verify P2-S2: the post-date twins (`cbsKey`, `<key>Started`) also cover the FIRM landing's title and description, which said the
  same "começa a ser cobrada em 01/01/2027" as the product landing lines the finding named. "Até a lei mudar, vale 01/01/2027" stays (still
  true). To reverse: drop the `cbsKey` calls in `LandingView`.
- W121 Chrome QA 1.11: the QA login-as lands on the firm's own site (`MailBrand::siteUrlOf`) when the address named a firm (firm host or
  `X-Firm`), the root otherwise — built from config, never the Host header echoed. Every other `balancia.frontend_url` read already went through
  `siteUrlOf` per firm or is the platform's root by design. To reverse: redirect to `config('balancia.frontend_url')` again.
- W122 Chrome QA 1.10: a `beta` lead's detail shows the beta form's rows (role, city/UF, clients band with the Site's band labels, message)
  instead of the empty diagnostic rows, and its consent summary is channel-aware ("contatado sobre o beta"); the stored text and version are
  shown as given. No API change — `LeadDetailResource` already sent the whole `profile`. No C# — spec behaviour (R29, D29) unchanged; this
  is the detail showing what was stored. To reverse: drop the `LEAD_CHANNEL.BETA` branches in `LeadView`.
- W123 Chrome QA 4.11/4.12: not reproduced on full page loads (headless Chromium on franco.localhost:5173, the running stack):
  `?marca=principal` clears `app.balancia:brand` and every later public call goes without `X-Brand`. 4.11 as scripted opens plain
  `/diagnostico` after 4.10's `?marca=prime`, which keeps Prime for the tab by design (rnc-3 R2). Pinned by `publicBrand.spec` and
  `brands.spec` (red with the main-brand clear removed). The cached FIRM brand was the real hole (5.21): kept as `{ firm, host }`,
  dropped by `reload()`, `forget()` on logout, "Sair" reloads even when `auth/me` fails. Not done: the 401 path in `errorHandler`
  (an import cycle `@Providers` → `@Composables`); the next `public/firm` answer replaces it. No C#.
- W124 Chrome QA 5.2: the Operador workspace, its landing (`/operador`) and the bootstrap Users screen ask `role: 'operador'` besides
  `users.read` (the manager holds it since F5a for /gestao/equipe); TheNavbar's footer drops its core Usuários/Permissões (the
  operator saw them twice). Personalização stays everyone's (browser preferences). Franco's manager keeps "Canal RNC" under Gestão.
  `GET auth/users` still answers a manager 200 — the screen, not the data, is the operator's. No C# (A26's operator rail unchanged;
  the manager never had the group in the spec). To reverse: drop `role` from `WORKSPACES`/the two routes and restore the footer entries.
- W125 Chrome QA 3.4 (first "Salvar" on /gestao/escritorio without a toast): not reproduced — a first save and a second each toast once
  (`FirmContactView` spec, red with the first toast skipped); the screen keeps no dirty state. Likely the driver read the page after the
  3.5 s toast had gone, or a Chrome `type="time"` field not yet committed (the inline "horário" error, no toast). Left as is.
- W126 Chrome QA 5.21, second round (rail's account "Sair" during a view-as → root's login in Alvorada's brand, sessionStorage
  empty): reproduced headless on the live stack — after `POST auth/logout` the `GET public/firm` that `forget()` sends was
  `net::ERR_ABORTED`. `completeLogout` pushes the login and forgets in the same tick; the route guard (`attachAuthGuard`) aborts every
  request in flight on that navigation, a cancelled `API` call never settles, so the firm stayed null and the translations kept
  Alvorada's `{firmShort}` / `{firmName}`. Picked: the brand read outlives navigation (`outlivesNavigation` on `ApiParams`, no global
  signal) — the brand is the page's, not a screen's, and every `forget()` / `reload()` / `load()` caller is then safe whatever it
  navigates around it. Rejected: reordering (`push().then(forget)`) — fixes one caller and leaves the trap; a full reload of `/entrar`
  — drops the "Até logo" toast and the SPA's own reset. The 401 path (session expired mid view-as) still does not call `forget()`
  (bcd247c's Known Gap). Reverse: drop the flag from `useFirmBrand`.
- W127 Chrome QA 4.11/4.12 (lead 86 "Franco Prime" with Prime's consent after a full load of `/diagnostico?marca=principal`):
  reproduced headless on the live stack. The SPA was right — the second start left without `X-Brand`, title "Franco Contabilidade"
  — and the API answered the SAME token with Prime's consent: `LeadService::startLead` reopens the visitor's open `visitante`
  (same `balancia:visitor` uuid in localStorage, no stored diagnostic token) and kept the brand it was born under. The hypothesis of a
  resumed client-side token was wrong; the resume is server-side, by visitor. Picked: reopen only under the same brand, else a new
  lead of the current one (C24) — keeps rnc-3 R4's "brand written once" and the per-brand start counts honest. Rejected: re-brand
  the reopened lead (rewrites where a counted Prime start came from); re-apply the lead's brand to the page (overrides the visitor's
  explicit `?marca=`). Cost: an empty Prime `visitante` stays on the board (QA-only path). Also: `ResolveCurrentBrand` sets the main
  brand on a request without the header — `CurrentBrand` is `scoped` and kept the previous request's brand inside one test.
