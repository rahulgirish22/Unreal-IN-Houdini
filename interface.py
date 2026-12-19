"""Keep serialized node types, lookup keys, cache paths and native plugin IDs stable."""
import re

def update_labels(h):
    brand='Unreal IN Houdini'
    for f in h.rglob('*'):
        if not f.is_file() or f.suffix not in ('.shelf','.ds','.py'):
            continue
        s=f.read_text(encoding='utf8')
        if f.suffix=='.shelf':
            s=s.replace('label="hdUE','label="'+brand).replace('>hdUE<','>'+brand+'<').replace('an hdUE ','an '+brand+' ')
        elif f.suffix=='.ds':
            s=re.sub(r'\bhdUE\b',brand,s)
        else:
            s=s.replace('RA Unreal Engine','Unreal Engine')
            s=s.replace('hdUE Render Settings',brand+' Render Settings').replace('hdUE caches',brand+' caches')
            s=s.replace('hdUE: ',brand+': ').replace('hdUE Houdini: ',brand+': ')
            s=s.replace('hdUE Substrate Material Builder',brand+' Substrate Material Builder')
            s=s.replace('"hdUE_render_settings"','"unreal_in_houdini_render_settings"')
        f.write_text(s,encoding='utf8')
