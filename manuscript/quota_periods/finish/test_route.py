import tempfile,json
from pathlib import Path
from orchestrate import route
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/'formal').mkdir()
    for value,expected in [(True,'PROTOTYPE_AND_VALIDATE'),(False,'MEASUREMENT_PAPER'),('false',None)]:
        (root/'formal/analysis.json').write_text(json.dumps({'screen':{'advance':value}}))
        try:assert route(root)==expected
        except ValueError:assert expected is None
print('PASS: both routes and invalid input')
from policy import Selector
s=Selector(dict(advance=True,fixed='H25',by_mode={'burst':'H50','closed':'H5'}))
assert [s.step('burst') for _ in range(2)]==['H25','H50']
assert s.step('closed')=='H50' and s.step('closed',True)=='H25'
assert all(s.step('closed')=='H25' for _ in range(6))
assert s.step('closed')=='H5' and s.step('unknown')=='H25'
print('PASS: hysteresis, fallback and cooldown on synthetic inputs')
