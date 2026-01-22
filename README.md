# 🔷 Spherepaths MVP V3.0 - Complete Implementation

## Overview

**Spherepaths** é um algoritmo de exploração adaptativa que realiza **regime-switching geométrico** em ambientes contextuais não-estacionários.

Este repositório contém a implementação MVP (Minimal Viable Product) **V3.0** totalmente alinhada com a teoria fundamentada em geometrias múltiplas.

---

## 📁 Arquivos do Projeto

### Code
- **`spherepaths_mvp_python_implementation.py`** (16 KB)
  - Implementação completa V3.0
  - 4 geometrias (Euclidean, Spherical, Hyperbolic, Distorted)
  - Transferência de conhecimento entre regimes
  - Experimento de ablação completo

### Documentation
- **`V3_REFINEMENTS_SUMMARY.md`** - Detalhes dos refinamentos
- **`BEFORE_AFTER_COMPARISON.md`** - Evolução do código

### Visualizations
- **`spherepaths_v3_refinements.png`** - Resultados gráficos

---

## 🚀 Quick Start

```bash
python spherepaths_mvp_python_implementation.py
```

---

## 🎯 V3.0 Refinements

✅ **A. Geometria Hiperbólica**: Modelo Poincaré com curvatura negativa  
✅ **B. Produtos Internos**: Específicos por geometria (Minkowski para hiperbólica)  
✅ **C. Transferência de Conhecimento**: Parâmetros preservados entre regimes  

---

## 📊 Results

| Agent | Regret | Switches | Ganho |
|-------|--------|----------|-------|
| Spherepaths V3.0 | 343.26 | 1 | +44.93 ✅ |
| Baseline | 388.18 | 0 | - |

**Status**: ✅ Production Ready (V3.0)