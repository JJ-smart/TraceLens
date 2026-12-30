"""将回放结果嵌入静态页面，浏览器打开时无需网络。"""
from pathlib import Path
import json
base=Path(__file__).resolve().parent
data=json.loads((base/'evidence/results.json').read_text(encoding='utf8'))
page=(base/'page.html').read_text(encoding='utf8')
payload=json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
(base/'index.html').write_text(page.replace('__RESULTS__',payload),encoding='utf8')
