# Graph Report - local-tutor  (2026-11-09)

## Corpus Check
- Corpus is ~3,200 words - fits in a single context window. You may not need a graph.

## Summary
- 70 nodes · 92 edges · 13 communities (9 shown, 4 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 5 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Product Docs & Privacy
- Package Metadata
- React UI Dependencies
- App Core Modules
- App Helper Functions
- Tailwind Tooling
- Vite Build Chain
- React Entry & Mic Hook
- NPM Scripts
- GitHub Repository Meta
- PostCSS Package

## God Nodes (most connected - your core abstractions)
1. `App()` - 8 edges
2. `Local Tutor` - 8 edges
3. `react` - 5 edges
4. `scripts` - 4 edges
5. `repository` - 3 edges
6. `lucide-react` - 3 edges
7. `react-dom` - 3 edges
8. `react-markdown` - 3 edges
9. `@vitejs/plugin-react` - 3 edges
10. `vite` - 3 edges

## Surprising Connections (you probably didn't know these)
- `Emerald tutor brand mark` --conceptually_related_to--> `Local Tutor`  [INFERRED]
  public/favicon.svg → README.md
- `SPA HTML shell` --references--> `Emerald tutor brand mark`  [EXTRACTED]
  index.html → public/favicon.svg
- `SPA HTML shell` --conceptually_related_to--> `Local Tutor`  [INFERRED]
  index.html → README.md
- `Stay local rule` --semantically_similar_to--> `On-device privacy loop`  [INFERRED] [semantically similar]
  CLAUDE.md → README.md
- `App()` --calls--> `useAudioRecorder()`  [EXTRACTED]
  src/App.jsx → src/hooks/useAudioRecorder.js

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Local speech coaching pipeline** — readme_whisper_lm_studio, readme_ollama_llm, readme_macos_tts, readme_vite_proxy [EXTRACTED 1.00]

## Communities (13 total, 4 thin omitted)

### Community 0 - "Product Docs & Privacy"
Cohesion: 0.18
Nodes (11): Agent hot paths, SPA HTML shell, Emerald tutor brand mark, Corrections markdown block, Graphify architecture map, Local Tutor, macOS speechSynthesis TTS, Ollama LLM coach (+3 more)

### Community 1 - "Package Metadata"
Cohesion: 0.22
Nodes (8): author, description, keywords, license, name, private, type, version

### Community 2 - "React UI Dependencies"
Cohesion: 0.25
Nodes (8): dependencies, lucide-react@^0.468.0, react@^18.3.1, react-dom@^18.3.1, react-markdown@^9.0.1, lucide-react, react-dom, react-markdown

### Community 3 - "App Core Modules"
Cohesion: 0.33
Nodes (5): GOALS, LEVELS, PIPELINE, STUDY_PLAN, aiService

### Community 4 - "App Helper Functions"
Cohesion: 0.33
Nodes (6): App(), loadJson(), MarkdownMessage(), speakEnglish(), StatusBadge(), stripCorrectionsForSpeech()

### Community 5 - "Tailwind Tooling"
Cohesion: 0.40
Nodes (5): devDependencies, autoprefixer@^10.4.20, tailwindcss@^3.4.16, autoprefixer, tailwindcss

### Community 6 - "Vite Build Chain"
Cohesion: 0.40
Nodes (4): vite@^6.0.3, @vitejs/plugin-react@^4.3.4, vite, @vitejs/plugin-react

### Community 8 - "NPM Scripts"
Cohesion: 0.50
Nodes (4): scripts, build, dev, preview

### Community 9 - "GitHub Repository Meta"
Cohesion: 0.67
Nodes (3): repository, type, url

## Knowledge Gaps
- **4 isolated node(s):** `Client-side Study Planner`, `Graphify architecture map`, `Corrections markdown block`, `Agent hot paths`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 26 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `react` connect `React Entry & Mic Hook` to `Package Metadata`, `React UI Dependencies`, `App Core Modules`?**
  _High betweenness centrality (0.100) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Local Tutor` (e.g. with `SPA HTML shell` and `Emerald tutor brand mark`) actually correct?**
  _`Local Tutor` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Client-side Study Planner`, `Graphify architecture map`, `Corrections markdown block` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Why does `lucide-react` connect `React UI Dependencies` to `Package Metadata`, `App Core Modules`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Why does `react-markdown` connect `React UI Dependencies` to `Package Metadata`, `App Core Modules`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._