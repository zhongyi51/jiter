set -euo pipefail
export JSON_CASES=$PWD/json-cases
python3 -m venv qaenv
qaenv/bin/pip install --disable-pip-version-check uv==0.14.0
export PATH="$PWD/qaenv/bin:$PATH"
cp pyproject.toml uv.lock exact/
cd exact
unset VIRTUAL_ENV
uv sync --frozen --group dev --all-packages --python 3.12
uv run --no-sync python -c 'import sys,jiter;print("RESULT Python",sys.version,jiter.__version__);assert jiter.__version__=="0.21.0"'
uv run --no-sync pytest crates/jiter-python/tests -q --color=no -p no:pretty | tee ../pytest.txt
echo "RESULT pytest $(tail -n 3 ../pytest.txt | tr '\n' ' ')"
echo 'VERIFIED Python suite'
