"""Independent projects for frozen 3.0; run once to create a pinned manifest."""
from .replay import HERE
from ..real.reproduce import git
import json

PROJECTS={'B':('mahmoud/boltons','boltons'), 'P':('dgilland/pydash','src/pydash'),
          'W':('jquast/wcwidth','wcwidth'),'J':('jmespath/jmespath.py','jmespath'),
          'D':('dateutil/dateutil','src/dateutil')}

SPEC=[
 ('B01','c1c25da','mathutils','bits','位数边界'),
 ('B02','eb65901','tableutils','test_table or test_to_text','空表与表头'),
 ('B03','ead236e','iterutils','backoff','常数退避系数'),
 ('B04','2873144','statsutils','test_','统计排序和缓存'),
 ('B05','f5f5cd8','iterutils','guiderator','序号长度边界提示'),
 ('P01','4fb9058','strings','replace_start or replace_end','字符串首尾重复替换'),
 ('P02','aaf2b18','numerical','centered_statistics or test_variance or test_std_deviation','大数附近的方差'),
 ('P03','719f709','strings','test_url','根路径拼接'),
 ('P04','3d14e67','predicates','test_is_nan','非数值判别'),
 ('P05','dd0a72a','numerical','rounding or test_round_','负精度舍入'),
 ('P06','79e5276','predicates','test_is_match and not deep','集合匹配'),
 ('P07','96a6652','strings','test_url','路径大小写'),
 ('P08','644e1b3','collections','test_includes','字节包含查询'),
 ('P09','99a99ec','objects','test_omit','删除嵌套路径后的索引'),
 ('P10','071add9','strings','test_truncate','截断分隔符上下文'),
 ('P11','9b58224','strings','test_pad','超大宽度补齐'),
 ('W01','030b4b5','justify','test_center or test_ljust or test_rjust','终端文本居中'),
 ('W02','c290e10','grapheme','reverse','反向字素边界'),
 ('W03','36d0c36','clip','test_clip_tab','制表符宽度为零'),
 ('J01','b893fc2','search','test_','字符串大小比较'),
 ('J02','cefe47c','lexer','TestRegexLexer','数字词法错误类型'),
 ('J03','cad5978','parser','TestErrorMessages','不完整表达式提示'),
 ('J04','f23b196','functions','TestFunctions','函数参数类型错误消息'),
 ('J05','90210ba','lexer','TestRegexLexer','空表达式的词法提示'),
 ('D01','d23ff76','relativedelta','test','闰年最后一天'),
 ('D02','6899421','relativedelta','test','相对日期与空值比较'),
 ('D03','950abb6','rrule','testXNamed or testStrCase or testStrSpaces or testStrAppendRRULEToken','循环日期规则扩展字段'),
 ('D04','5cf3e3c','isoparser','test_isodate or test_parse_isodate or test_year_month_day','日期错误文本'),
 ('D05','424a438','isoparser','test_datetime_midnight or test_year_month_day or test_year_only','午夜 24 点处理'),
 ('D06','3364cdb','parser','test_BYd_corner_case or test_rounding_floatlike_strings or test_decimal_error','月份年份日期组合'),
 ('D07','79d2e48','parser','TestOutOfBounds','月份越界错误类型'),
]

if __name__=='__main__':
    rows=[]
    for id,rev,test,selector,title in SPEC:
        project,package=PROJECTS[id[0]]
        if id.startswith('D') and int(id[1:])>=4:package='dateutil'
        r=dict(id=id,project=project,package=package,selector=selector,title=title)
        fix=git(r,'rev-parse',rev+'^{commit}').decode().strip()
        bug=git(r,'rev-parse',fix+'^1').decode().strip()
        base=git(r,'rev-parse',bug+'~30').decode().strip()
        files=git(r,'diff','--name-only',bug,fix,'--','*.py').decode().splitlines()
        name,=[p for p in files if p.endswith('/test_'+test+'.py')]
        rows.append(dict(**r,fix=fix,bug=bug,base=base,test=name,subject=git(r,'show','-s','--format=%s',fix).decode().strip()))
    (HERE/'manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
