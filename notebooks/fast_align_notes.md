## Using fast_align with BhaashikPyAlign (notebook tips)

1. **Install/compile** `fast_align`  
   ```bash
   git clone https://github.com/clab/fast_align.git
   cd fast_align
   mkdir build && cd build
   cmake ..
   make
   # binary at build/fast_align
   ```

2. **Place on PATH** or note the full path (e.g., `/path/to/fast_align/build/fast_align`). You can export `FAST_ALIGN_BIN=/path/to/fast_align` and read it in your notebook.

3. **Notebook snippet** to run alignments:
   ```python
   from bhaashik_py_align import FastAlignWrapper

   binary_path = "/path/to/fast_align"  # or "fast_align" if on PATH
   aligner = FastAlignWrapper(binary_path=binary_path)

   pair = aligner.align_sentences("the cat sat", "le chat assis")
   print(pair.get_aligned_targets(0))
   ```

4. **Colab note**: fast_align is not preinstalled. You can `apt-get` build tools and compile as above (may take ~2–3 minutes).
