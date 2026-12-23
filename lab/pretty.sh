set -euo pipefail
mkdir -p out/jackson
url=https://repo.maven.apache.org/maven2
for lib in core databind;do
    curl -fsSL --retry 3 "$url/tools/jackson/core/jackson-$lib/3.3.1/jackson-$lib-3.3.1.jar" -o out/jackson/$lib.jar
done
curl -fsSL --retry 3 "$url/com/fasterxml/jackson/core/jackson-annotations/2.22/jackson-annotations-2.22.jar" -o out/jackson/annotations.jar
sha256sum -c <<'DIGEST'
8a5fb3771f8ead7123bde52b5cf8d704e2e528547f0a67a1cf12b459971226eb  out/jackson/core.jar
da2c7a89502cec02cbfaa725a27ea7fe7b3668f01040f1fd8be0de739b7994a0  out/jackson/databind.jar
21ddb598807d3a51a876704eb979d9296e1c6a6f47ab1826ff88c6d6a127a2d0  out/jackson/annotations.jar
DIGEST
java -cp 'out/jackson/*' lab/Pretty.java twitter electron
python3 - <<'PY'
import json,pathlib
for k in ('twitter','electron'):
 p=pathlib.Path('data',k+'.json')
 q=pathlib.Path('data',k+'jackson.json')
 assert json.loads(p.read_bytes())==json.loads(q.read_bytes()) and b'" : ' in q.read_bytes()
PY
