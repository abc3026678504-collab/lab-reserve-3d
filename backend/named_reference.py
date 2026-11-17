"""Read named records without loading presentation styles or sending entire rosters."""
import re
import posixpath
from io import BytesIO
from pathlib import Path
from .file_formats import _open_zip, _member, _parse_xml, _cell_value, qn


def normalized_name(value):
    return re.sub(r'\s+', '', str(value or '')).strip()


def column_index(letters):
    value = 0
    for letter in letters:
        value = value * 26 + ord(letter) - 64
    return value


def workbook_tables(data, filename):
    """Sparse cells and merged ranges, preserving row/column coordinates."""
    extension = Path(filename).suffix.lower()
    if extension == '.xls':
        import xlrd
        book = xlrd.open_workbook(file_contents=data, formatting_info=True)
        try:
            return [(s.name, {(r+1,c+1): str(int(v)) if isinstance(v,float) and v.is_integer() else str(v)
                              for r in range(s.nrows) for c in range(s.ncols) if (v:=s.cell_value(r,c)) != ''},
                     [(a+1,b,c+1,d) for a,b,c,d in s.merged_cells], set()) for s in book.sheets()]
        finally:
            book.release_resources()
    if extension != '.xlsx':
        raise ValueError('按姓名核对的汇总数据需使用Excel文件')
    result = []
    with _open_zip(data) as archive:
        shared = []
        payload = _member(archive,'xl/sharedStrings.xml')
        if payload is not None:
            shared = [''.join(t.text or '' for t in e.iter(qn('s:t'))) for e in _parse_xml(payload,'sharedStrings').findall(qn('s:si'))]
        rels = _parse_xml(_member(archive,'xl/_rels/workbook.xml.rels'),'workbook relationships')
        targets = {r.get('Id'):r.get('Target','') for r in rels if r.get('TargetMode') != 'External'}
        root = _parse_xml(_member(archive,'xl/workbook.xml'),'workbook')
        for sheet in root.iter(qn('s:sheet')):
            target = targets.get(sheet.get(qn('r:id')))
            if not target: raise ValueError('汇总表缺少工作表关联，无法完整读取')
            path = posixpath.normpath(target.lstrip('/') if target.startswith('/') else 'xl/'+target)
            if not path.startswith('xl/'): raise ValueError('工作表路径无效')
            payload = _member(archive,path)
            if payload is None: raise ValueError('汇总表工作表内容缺失')
            xml = _parse_xml(payload,path)
            cells, pending, merges = {}, set(), []
            for cell in xml.iter(qn('s:c')):
                match = re.fullmatch(r'([A-Z]+)(\d+)',cell.get('r',''))
                if not match: raise ValueError('汇总表单元格坐标缺失')
                coordinate = (int(match[2]),column_index(match[1]))
                value = _cell_value(cell,shared).strip()
                cells[coordinate] = value
                if cell.find(qn('s:f')) is not None and not value: pending.add(coordinate)
            for merged in xml.iter(qn('s:mergeCell')):
                match = re.fullmatch(r'([A-Z]+)(\d+):([A-Z]+)(\d+)',merged.get('ref',''))
                if match: merges.append((int(match[2]),int(match[4]),column_index(match[1]),column_index(match[3])))
            result.append((sheet.get('name') or 'Sheet',cells,merges,pending))
    return result


def personal_reference(data, filename, name):
    matches = []
    for title,cells,merges,pending in workbook_tables(data,filename):
        headers = sorted((r,c) for (r,c),value in cells.items() if normalized_name(value)=='姓名')
        for header_row,name_column in headers:
            end = min((r for r,c in headers if c==name_column and r>header_row),default=float('inf'))
            for (r,c),value in cells.items():
                if c!=name_column or not header_row<r<end or normalized_name(value)!=normalized_name(name): continue
                if any(row==r for row,col in pending): raise ValueError('同名记录包含无缓存结果的公式，请计算并保存Excel后再核对')
                record = {}
                max_col = max(col for row,col in cells if row in (header_row,r))
                for col in range(1,max_col+1):
                    leaf = cells.get((header_row,col),'')
                    parents = []
                    # Only the preceding two header rows; merge propagation is confined to headers.
                    for hr in (range(1,header_row) if header_row <= 3 else []):
                        parent = cells.get((hr,col),'')
                        for start,stop,left,right in merges:
                            if start<=hr<=stop and left<=col<=right: parent=cells.get((start,left),'')
                        if parent and parent not in parents: parents.append(parent)
                    label = ' / '.join(parents+[leaf] if leaf and leaf not in parents else parents) or f'列{col}'
                    if label in record: label += f' [列{col}]'
                    record[label] = cells.get((r,col),'')
                matches.append({'sheet':title,'row':r,'name':name,'values':record})
    if not matches: raise ValueError(f'汇总表未找到姓名“{name}”，请核对材料姓名及管理员所选总表；用户名不参与匹配')
    if len(matches)>1: raise ValueError(f'汇总表中姓名“{name}”有{len(matches)}条记录，存在同名歧义，请管理员确认对应记录，不能自动任选一行')
    return matches[0]


def is_tabular_roster(data, filename):
    """Recognize roster headers, not a horizontal personal form used as an example."""
    for _, cells, _, _ in workbook_tables(data, filename):
        for (row, col), value in cells.items():
            if normalized_name(value) != '姓名':
                continue
            labels = {normalized_name(v) for (r, c), v in cells.items() if r == row and c != col}
            if labels & {'学号', '用户编号', '编号', '分数', '成绩', '得分', '基本分', '学业分', '综合测评分', '班级', '班级/小组'}:
                return True
    return False


def is_personal_example(data, filename):
    """Horizontal name/value forms are examples, not column-oriented rosters."""
    labels = {'姓名', '学号', '用户编号', '编号', '成绩', '分数', '性别', '班级', '专业', '学院', '籍贯', '基本分'}
    for _, cells, _, _ in workbook_tables(data, filename):
        for (row, col), value in cells.items():
            if normalized_name(value) == '姓名':
                right = normalized_name(cells.get((row, col + 1), ''))
                if right and right not in labels and len(right) <= 64 and not right.isnumeric():
                    return True
    return False


def material_name(files, inspected):
    names = set()
    for row in files:
        text = inspected[row['id']]['text'].split('[批注 ',1)[0]
        for match in re.finditer(r'(?:^|[\t\n;；])\s*姓\s*名\s*[:：\t]\s*([^\t\n;；]+)',text):
            name = normalized_name(match[1])
            if name and not any(ch in name for ch in '{}<>') and len(name)<=64: names.add(name)
        if Path(row['name']).suffix.lower() in ('.xlsx','.xls'):
            for title,cells,merges,pending in workbook_tables(row['document'],row['name']):
                for (r,c),value in cells.items():
                    if normalized_name(value)!='姓名': continue
                    labels = {'姓名','学号','用户编号','成绩','分数','班级','专业','性别','学院','年级','年龄','基本分'}
                    right = normalized_name(cells.get((r,c+1),''))
                    value = right if right and right not in labels else normalized_name(cells.get((r+1,c),''))
                    if value and value not in labels and not value.isnumeric(): names.add(value)
    if len(names)!=1:
        raise ValueError('材料中未识别到唯一明确的姓名，请填写“姓名”字段；多份材料姓名须一致，用户名不参与匹配')
    return next(iter(names))
