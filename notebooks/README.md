# BhaashikPyAlign Jupyter Notebooks

Interactive tutorials for learning BhaashikPyAlign. Perfect for Google Colab, Jupyter Lab, or any Jupyter environment!

## 📓 Available Notebooks

### 1. API Tutorial: Manual Alignment Operations
**File**: `BhaashikPyAlign_API_Tutorial.ipynb`

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bhaashik/BhaashikPyAlign/blob/refactor/reconcile-pyalign/notebooks/BhaashikPyAlign_API_Tutorial.ipynb)

**What you'll learn**:
- Installing BhaashikPyAlign
- Parsing GIZA++ alignment format
- Adding and removing alignments manually
- Working with Indic languages (Hindi, Bhojpuri, etc.)
- GDFA symmetrization
- Working with multiple sentence pairs
- Saving and loading alignment files
- Complete workflow for manual alignment correction

**Requirements**:
- Python 3.8+
- sortedcontainers

**Time**: ~30 minutes

---

### 2. Auto-Alignment Tutorial: Neural Alignment with BERT
**File**: `BhaashikPyAlign_AutoAlign_Tutorial.ipynb`

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bhaashik/BhaashikPyAlign/blob/refactor/reconcile-pyalign/notebooks/BhaashikPyAlign_AutoAlign_Tutorial.ipynb)

**What you'll learn**:
- Installing awesome-align with GPU/CPU support
- Automatic word alignment using multilingual BERT
- Working with 104+ languages
- Combining automatic + manual correction
- Configuring alignment parameters (layers, thresholds, extraction methods)
- Batch processing multiple sentence pairs
- Bidirectional alignment + GDFA symmetrization
- Exporting to multiple formats
- Performance optimization tips
- Complete end-to-end workflow

**Requirements**:
- Python 3.8+
- sortedcontainers
- awesome-align (includes PyTorch)
- ~700MB for BERT model (downloads on first use)
- fast_align binary (optional, for statistical alignment examples; compile from https://github.com/clab/fast_align and ensure it is on PATH)

**Time**: ~45 minutes

**Recommended**: Use GPU for 10-50x speedup (free on Google Colab!)

---

## 🚀 Quick Start

### Option 1: Google Colab (Recommended)

Click the "Open in Colab" badge above any notebook. Everything runs in the cloud with free GPU access!

### Option 2: Local Jupyter

```bash
# Install Jupyter
pip install jupyter

# Clone repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign/notebooks

# Start Jupyter
jupyter notebook
```

### Option 3: JupyterLab

```bash
# Install JupyterLab
pip install jupyterlab

# Start JupyterLab
jupyter lab
```

### Option 4: VS Code

1. Install the Jupyter extension in VS Code
2. Open the notebook file
3. Select Python kernel
4. Run cells!

---

## 📋 Prerequisites

### For API Tutorial (Notebook 1)
```bash
pip install sortedcontainers
pip install git+https://github.com/bhaashik/BhaashikPyAlign.git@refactor/reconcile-pyalign
```

### For Auto-Alignment Tutorial (Notebook 2)
```bash
pip install sortedcontainers
pip install awesome-align  # Includes PyTorch (~900MB)
pip install git+https://github.com/bhaashik/BhaashikPyAlign.git@refactor/reconcile-pyalign
```

**Note**: First run of auto-alignment will download ~700MB BERT model.

### Quick recreation of the whole setup (local)
```bash
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign
conda create -n bhaashik_py_align python=3.12 -y
conda activate bhaashik_py_align
pip install -e .
pip install sortedcontainers pytest pytest-cov
# Optional neural: pip install awesome-align
# Optional statistical: build fast_align (see fast_align_notes.md) and set FAST_ALIGN_BIN or put on PATH
# Tests (set TMPDIR if needed): TMPDIR=./tmp pytest -q
```

---

## 🎯 Which Notebook Should I Start With?

| Your Goal | Start With | Then Try |
|-----------|------------|----------|
| Learn the basics | API Tutorial | Auto-Alignment Tutorial |
| Manual correction tools | API Tutorial | - |
| Automatic alignment | Auto-Alignment Tutorial | API Tutorial (for corrections) |
| Production pipeline | Auto-Alignment Tutorial | API Tutorial (for post-processing) |
| Indic language support | Either (both support UTF-8!) | - |

---

## 💡 Tips for Using Notebooks

### Google Colab Tips

1. **Enable GPU**: Runtime → Change runtime type → Hardware accelerator → GPU
2. **Save to Drive**: File → Save a copy in Drive
3. **Download outputs**: Files icon (left sidebar) → Right-click file → Download
4. **Share**: Share button (top-right) → Get shareable link

### General Tips

1. **Run cells in order**: Use Shift+Enter to run and move to next cell
2. **Restart if stuck**: Runtime → Restart runtime (or Kernel → Restart)
3. **Check outputs**: Outputs appear below each cell
4. **Modify examples**: Feel free to change source/target sentences!
5. **Save your work**: Notebooks auto-save, but manually save important changes

---

## 📚 Additional Resources

- **Main Documentation**: [../README.md](../README.md)
- **Architecture Guide**: [../CLAUDE.md](../CLAUDE.md)
- **awesome-align Integration**: [../AWESOME_ALIGN_INTEGRATION.md](../AWESOME_ALIGN_INTEGRATION.md)
- **Test Report**: [../TEST_REPORT.md](../TEST_REPORT.md)
- **Python Examples**: [../examples/](../examples/)

---

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'bhaashik'"

**Solution**: Run the installation cell:
```python
!pip install git+https://github.com/bhaashik/BhaashikPyAlign.git@refactor/reconcile-pyalign
```

### "CUDA out of memory" (GPU error)

**Solution**: Use CPU instead:
```python
aligner = AwesomeAlignWrapper(device='cpu')
```

### Model download is slow

**Solution**: Be patient! ~700MB model downloads on first use (10-30 minutes depending on connection). It's cached for future runs.

### Kernel keeps dying

**Solution**:
- Restart runtime and run cells again
- On Colab: Runtime → Factory reset runtime
- Reduce batch size if processing many pairs

---

## 🤝 Contributing

Found an issue or want to improve a notebook?

1. Fork the repository
2. Make your changes
3. Test in Colab/Jupyter
4. Submit a pull request

---

## 📝 License

See main repository for license information.

---

## ✨ Examples of What You Can Build

After completing these notebooks, you'll be able to:

- ✅ Build alignment correction tools
- ✅ Create parallel corpus alignment pipelines
- ✅ Develop translation memory systems
- ✅ Build multilingual NLP applications
- ✅ Research word alignment algorithms
- ✅ Create language learning tools
- ✅ Build annotation interfaces

---

**Happy learning! 🎓✨**

Questions? Check the main [README](../README.md) or open an issue!
