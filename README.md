# Custom LLVM Optimisation-Remark Pipeline

This repository provides a tiny, self-contained toolchain that turns raw LLVM *optimisation-remark* YAML files into easy-to-read statistics.

```
 collect  →  parse  →  analyse  →  numbers
*.opt.yaml    buckets     summary
```

---
## 1. Repository layout

| Path | Purpose |
|------|---------|
| `parsing-yml-files.sh` | Reads every `*.opt.yaml` file in the current directory and splits the YAML documents into three buckets:<br> • **SLP** (`analyzing-slp-vectorizer.txt`)<br> • **Loop** (`analyzing-loop-vectorize.txt`)<br> • **Misc** (`analyzing-misc.txt`) |
| `analyzing-yml-files.py` | Counts **Passes vs. Misses** and aggregates *miss reasons* for one or more of the above bucket files. |
| `run-opt-pipeline.sh` | Glue script that automates **collection → parsing → analysing**. |

---
## 2. Quick-start

```bash
# 0) Clone and enter the repo
$ git clone <your-fork-url>
$ cd custom-opt-viewer   # repo root

# 1) Ensure scripts are executable (once per clone)
$ chmod +x *.sh

# 2) Build your project with Clang and ‑fsave-optimization-record
$ export CC=clang CXX=clang++
$ export CFLAGS="-O3 -fsave-optimization-record"
$ export CXXFLAGS="$CFLAGS"
# … run your build …

# 3) Run the pipeline
# Syntax: ./run-opt-pipeline.sh <input-root> [output-dir]
#        <input-root>  – directory that holds or contains the *.opt.yaml files (e.g. your build dir)
#        [output-dir] – where to place the parsed/analysed reports. If omitted, a new
#                       timestamped directory called  opt-analysis-<date>  is created
#                       inside <input-root>.
$ ./run-opt-pipeline.sh /path/to/your/build/tree            # results → /path/to/your/build/tree/opt-analysis-YYYYmmdd-HHMMSS
$ ./run-opt-pipeline.sh /path/to/your/build/tree  results/  # results → ./results
```

When it finishes you will see something like:
```
[1/3] Collecting *.opt.yaml files from …
[2/3] Parsing optimisation-remark YAML files …
[3/3] Analysing parsed results …
Processed analyzing-slp-vectorizer.txt
  Passed documents: 247
  Missed documents: 93
…
======================== Summary ========================
Passes: 247
Fails:  93
Fail reasons:
NotPowerOfTwoVector, 35
SmallTripCount,      22
…
```
All intermediates and final reports live in the directory you passed as *output-dir* (or the timestamped default).

---
## 3. Requirements

* **Clang / LLVM** ≥ 10 — to produce optimisation-remarks.
* **yq** — command-line YAML processor (mike-farah flavour).
  * Debian/Ubuntu: `sudo snap install yq` or `apt install yq` (Ubuntu 24.04+)
* POSIX shell utilities (`bash`, `find`, `cp`, …).

---
## 4. Git usage