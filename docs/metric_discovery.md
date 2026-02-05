# Dynamic Metric Discovery

## Overview

The Architect Agent can **dynamically discover domain-specific quality metrics** from internet research, eliminating the need to manually define every possible metric for every project type.

This feature enables:
- **Automatic adaptation** to new domains and project types
- **Discovery of cutting-edge metrics** from recent research
- **Domain-specific optimization** beyond generic quality measures
- **Continuous learning** as new best practices emerge

## How It Works

### Workflow

```
1. Project Classification
   ↓
2. Internet Search
   "RPG game quality metrics best practices"
   ↓
3. LLM Extraction
   Parse search results → Extract metric definitions
   ↓
4. Code Generation
   Generate Python evaluation functions
   ↓
5. Integration
   Add to QualityContract alongside predefined metrics
```

### Architecture

```python
ArchitectAgent
├── Predefined Metrics (from registry)
│   ├── Visual metrics
│   ├── Usability metrics
│   ├── Game metrics
│   └── Engagement metrics
│
└── Discovered Metrics (from internet)
    ├── Search for domain-specific metrics