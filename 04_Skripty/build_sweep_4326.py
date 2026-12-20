"""Refresh the chart's embedded offline data using the verified sweep."""
import csv
import json
import re
from pathlib import Path

from sweep_4326 import MAP, RPM, OUT

PAGE = Path(__file__).resolve().parents[1] / 'docs/prujezd-4326.html'
LABELS = ('serie', 'V1', 'V2', 'V3', 'TUN_5WP4352', 'AC4329')


def build():
    if not __debug__:
        raise RuntimeError('Assertions required')
    with (OUT / 'prujezd.csv').open(encoding='utf-8-sig', newline='') as f:
        data = list(csv.DictReader(f))
    stats = json.loads((OUT / 'prujezd_kontrola.json').read_text(encoding='utf-8'))['results']
    assert len(data) == len(MAP)*len(RPM)
    graph = {}
    for pressure in MAP:
        subset = [r for r in data if int(r['MAP_kPa']) == pressure]
        assert [int(r['rpm']) for r in subset] == list(RPM)
        lines = [[int(r[k+'_pulse']) for r in subset] for k in LABELS]
        assert lines[0] == lines[-1]
        if pressure == 86:
            assert lines[2] == lines[3]
        for label, line in zip(LABELS, lines):
            s = stats[str(pressure)][label]
            assert (max(line), min(line), line[RPM.index(4000)]) == (s['max_T1'], s['min_T1'], s['at4000'])
        graph[pressure] = lines
    content = json.dumps(graph, separators=(',', ':'))
    page,n = re.subn(r'(<script type="application/json" id="sw-data">).*?(</script>)',
                     lambda m: m[1]+content+m[2], PAGE.read_text(encoding='utf-8'), flags=re.S)
    assert n == 1
    PAGE.write_text(page, encoding='utf-8', newline='\n')
    print(PAGE, len(content), 'bytes of data')


if __name__ == '__main__':
    build()
