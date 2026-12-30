"""Selection frozen before observing localization results. Pure formatting, iteration, scheduling."""
PROJECTS={
 'H':('python-humanize/humanize','src/humanize'),
 'M':('more-itertools/more-itertools','more_itertools'),
 'I':('jpvanhal/inflection','inflection'),
 'S':('dbader/schedule','schedule'),
}
# ID, repair prefix, test module, pytest expression, human description
CASES=[
 ('H01','11e62ee','tests/test_filesize.py','test_naturalsize','小数文件大小的显示'),
 ('H02','08cf2c3','tests/test_number.py','test_fractional','分数舍入成整数'),
 ('H03','ca892b3','tests/test_number.py','test_intword','极大数的单位进位'),
 ('H04','e46732e','tests/test_number.py','test_metric','计量单位进位后有效位数'),
 ('H05','7574e0c','tests/test_number.py','test_metric','跨 SI 前缀的舍入'),
 ('H06','823ad60','tests/test_filesize.py','test_naturalsize','文件单位边界进位'),
 ('H07','984526c','tests/test_number.py','test_intcomma','大整数千位分隔'),
 ('M01','71e070b','tests/test_more.py','AllUniqueTests','假值键函数被忽略'),
 ('M02','67fcf64','tests/test_more.py','BucketTests','假值校验器被忽略'),
 ('M03','af341af','tests/test_more.py','ReplaceTests','空序列替换产生填充值'),
 ('M04','edb3346','tests/test_more.py','NumericRangeTests','空范围反向迭代'),
 ('M05','adeda34','tests/test_more.py','ExactlyNTests','负数计数判断'),
 ('M06','62411c1','tests/test_more.py','SpyTests','修改预览影响后续迭代'),
 ('M07','def2dab','tests/test_more.py','OneTests or OnlyTests','自定义异常被替换'),
 ('M08','06f3181','tests/test_more.py','NthCombinationWithReplacementTests','可重复组合索引限制'),
 ('M09','f51a53b','tests/test_more.py','InterleaveEvenlyTests','交错合并空输入'),
 ('I01','f065930','test_inflection.py','camelize','空串转小驼峰'),
 ('I02','9060778','test_inflection.py','titleize and not linear','标题中的序数后缀'),
 ('I03','e32443b','test_inflection.py','titleize','非 ASCII 标题大小写'),
 ('S01','4a3b1a4','test_schedule.py','test_at_time','每日任务的时间格式'),
 ('S02','90bfdf3','test_schedule.py','to_string or repr','无名称任务的文本显示'),
 ('S03','0c2c14b','test_schedule.py','to_string or repr','随机时间范围显示'),
 ('S04','1dab2d4','test_schedule.py','test_at_time','每小时任务的分钟与秒'),
]
