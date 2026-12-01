# -*- coding: utf-8 -*-
# Copyright (C) 2026 Quadrat
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later version.
# This program is distributed WITHOUT ANY WARRANTY. See the LICENSE file or
# <https://www.gnu.org/licenses/gpl-3.0.html> for details.
"""
PointCloudImport - add-in do Fusion 360
Import chmur punktow .ply (ASCII i binarne) do inzynierii odwrotnej.

Co robi:
  * wyswietla chmure punktow jako grafike (Custom Graphics) - szybko, nawet miliony punktow,
    z kolorami z pliku (jesli sa),
  * opcjonalnie tworzy punkty szkicu (mozna sie do nich przyciagac przy rysowaniu),
  * opcjonalnie importuje siatke (Mesh Body), jesli .ply zawiera sciany/trojkaty,
  * zapamietuje zaimportowane chmury w projekcie i po ponownym otwarciu pliku
    wczytuje je automatycznie (grafika Custom Graphics nie jest zapisywana przez Fusion).
"""

import adsk.core
import adsk.fusion
import traceback
import json
import math
import os
import struct
import tempfile
import time

ADDIN_NAME = 'PointCloudImport'
ATTR_GROUP = 'PointCloudImport'
GFX_PREFIX = 'pcimport_'

CMD_IMPORT_ID = 'pcimport_cmd_import'
CMD_CLEAR_ID = 'pcimport_cmd_clear'
CMD_TOGGLE_ID = 'pcimport_cmd_toggle'
CMD_IDS = (CMD_IMPORT_ID, CMD_TOGGLE_ID, CMD_CLEAR_ID)
PANEL_IDS = ['InsertPanel', 'SolidScriptsAddinsPanel']
WORKSPACE_ID = 'FusionSolidEnvironment'

# Fusion pracuje wewnetrznie w centymetrach
UNIT_SCALE = {'mm': 0.1, 'cm': 1.0, 'm': 100.0, 'in': 2.54}
_UNIT_ALIASES = {'cale (in)': 'in'}

_app = None
_ui = None
_handlers = []
_last_dir = ''


# ---------------------------------------------------------------------------
#  Wersje jezykowe / Languages
# ---------------------------------------------------------------------------
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settings.json')
LANG_CHOICES = [('auto', 'Auto'), ('pl', 'Polski'), ('en', 'English')]

TEXTS = {
    'pl': {
        'cmd_import': 'Importuj chmurę punktów (.ply)',
        'cmd_import_tip': 'Import chmury punktów PLY ze skanera do inżynierii odwrotnej.',
        'cmd_clear': 'Usuń chmury punktów',
        'cmd_toggle': 'Pokaż / ukryj chmury punktów',
        'cmd_toggle_tip': 'Przełącza widoczność wszystkich chmur punktów.',
        'cmd_clear_tip': 'Usuwa wyświetlane chmury punktów z projektu.',
        'ok': 'Importuj',
        'browse': 'Wybierz plik .ply...',
        'file': 'Plik',
        'info': 'Info',
        'no_file': 'Nie wybrano pliku.',
        'units': 'Jednostki w pliku',
        'up_axis': 'Oś pionowa w pliku',
        'center': 'Wyśrodkuj XY, podłoga na Z=0',
        'max_points': 'Maks. punktów w podglądzie',
        'use_color': 'Użyj kolorów z pliku',
        'sketch_pts': 'Utwórz punkty szkicu (przyciąganie)',
        'sketch_max': 'Maks. punktów szkicu',
        'mesh': 'Importuj siatkę (jeśli są trójkąty)',
        'language': 'Język / Language',
        'lang_changed': 'Język zmieniony. Okno zmieni język po ponownym otwarciu.',
        'dlg_title': 'Wybierz chmurę punktów',
        'dlg_filter': 'Chmura punktów PLY (*.ply);;Wszystkie pliki (*.*)',
        'info_fmt': 'Punktów: {v}\nŚcian: {f}\nKolory: {c}, format: {fmt}',
        'yes': 'tak', 'no': 'nie',
        'read_error': 'Błąd odczytu: {e}',
        'error': 'Błąd:',
        'import_error': 'Błąd importu:',
        'start_error': 'Błąd uruchomienia',
        'stop_error': 'Błąd zatrzymania:',
        'need_design': 'Otwórz najpierw projekt (Design).',
        'no_points': 'Plik nie zawiera punktów.',
        'res_cloud': 'Chmura "{name}": {n} punktów (wyświetlono {shown}).',
        'res_sketch': 'Punkty szkicu: {n}.',
        'res_mesh': 'Siatka: {n} ścian.',
        'sketch_name': 'Chmura {name}',
        'prog_title': 'Punkty szkicu',
        'prog_msg': 'Tworzenie punktów: %v / %m',
        'cleared': 'Usunięto chmur: {n}\n(punkty szkicu i siatki usuń ręcznie z drzewa).',
        'missing': 'Nie udało się wczytać chmur punktów (brak pliku?):',
    },
    'en': {
        'cmd_import': 'Import point cloud (.ply)',
        'cmd_import_tip': 'Import a PLY point cloud from a scanner for reverse engineering.',
        'cmd_clear': 'Remove point clouds',
        'cmd_toggle': 'Show / hide point clouds',
        'cmd_toggle_tip': 'Toggles visibility of all point clouds.',
        'cmd_clear_tip': 'Removes displayed point clouds from the design.',
        'ok': 'Import',
        'browse': 'Select .ply file...',
        'file': 'File',
        'info': 'Info',
        'no_file': 'No file selected.',
        'units': 'Units in file',
        'up_axis': 'Up axis in file',
        'center': 'Center XY, floor at Z=0',
        'max_points': 'Max. points in preview',
        'use_color': 'Use colors from file',
        'sketch_pts': 'Create sketch points (snapping)',
        'sketch_max': 'Max. sketch points',
        'mesh': 'Import mesh (if faces present)',
        'language': 'Język / Language',
        'lang_changed': 'Language changed. The dialog will switch when reopened.',
        'dlg_title': 'Select point cloud',
        'dlg_filter': 'PLY point cloud (*.ply);;All files (*.*)',
        'info_fmt': 'Points: {v}\nFaces: {f}\nColors: {c}, format: {fmt}',
        'yes': 'yes', 'no': 'no',
        'read_error': 'Read error: {e}',
        'error': 'Error:',
        'import_error': 'Import error:',
        'start_error': 'Startup error',
        'stop_error': 'Stop error:',
        'need_design': 'Open a design first.',
        'no_points': 'The file contains no points.',
        'res_cloud': 'Cloud "{name}": {n} points ({shown} displayed).',
        'res_sketch': 'Sketch points: {n}.',
        'res_mesh': 'Mesh: {n} faces.',
        'sketch_name': 'Cloud {name}',
        'prog_title': 'Sketch points',
        'prog_msg': 'Creating points: %v / %m',
        'cleared': 'Point clouds removed: {n}\n(delete sketch points and meshes manually from the browser).',
        'missing': 'Could not load point clouds (file missing?):',
    },
}


def load_settings():
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(data):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


def lang_setting():
    v = load_settings().get('language', 'auto')
    return v if v in ('auto', 'pl', 'en') else 'auto'


def current_lang():
    v = lang_setting()
    if v != 'auto':
        return v
    try:
        ul = _app.preferences.generalPreferences.userLanguage
        if ul == getattr(adsk.core.UserLanguages, 'PolishLanguage', -999):
            return 'pl'
    except Exception:
        pass
    return 'en'


def T(key, **kw):
    s = TEXTS.get(current_lang(), TEXTS['en']).get(key) or TEXTS['en'].get(key, key)
    return s.format(**kw) if kw else s


def update_button_names():
    """Probuje odswiezyc nazwy przyciskow bez restartu add-inu."""
    for cid, n, tip in ((CMD_IMPORT_ID, 'cmd_import', 'cmd_import_tip'),
                        (CMD_TOGGLE_ID, 'cmd_toggle', 'cmd_toggle_tip'),
                        (CMD_CLEAR_ID, 'cmd_clear', 'cmd_clear_tip')):
        try:
            d = _ui.commandDefinitions.itemById(cid)
            if d:
                d.name = T(n)
                d.tooltip = T(tip)
        except Exception:
            pass


# ---------------------------------------------------------------------------
#  Czytnik PLY (bez numpy - Fusion nie ma go w standardzie)
# ---------------------------------------------------------------------------
_PLY_TYPES = {
    'char': 'b', 'int8': 'b', 'uchar': 'B', 'uint8': 'B',
    'short': 'h', 'int16': 'h', 'ushort': 'H', 'uint16': 'H',
    'int': 'i', 'int32': 'i', 'uint': 'I', 'uint32': 'I',
    'float': 'f', 'float32': 'f', 'double': 'd', 'float64': 'd',
}


def _split_header(data):
    pos = data.find(b'end_header')
    if not data.startswith(b'ply') or pos < 0:
        raise ValueError('To nie jest poprawny plik PLY (brak "ply" / "end_header").')
    nl = data.find(b'\n', pos)
    if nl < 0:
        nl = len(data) - 1
    header = data[:nl].decode('ascii', errors='replace')
    return header, nl + 1


def parse_ply_header(header):
    fmt = None
    elements = []
    for raw in header.splitlines():
        parts = raw.strip().split()
        if not parts:
            continue
        key = parts[0]
        if key == 'format':
            fmt = parts[1]
        elif key == 'element':
            elements.append({'name': parts[1], 'count': int(parts[2]), 'props': []})
        elif key == 'property' and elements:
            if parts[1] == 'list':
                elements[-1]['props'].append(
                    {'name': parts[4], 'list': True, 'ctype': parts[2], 'itype': parts[3]})
            else:
                elements[-1]['props'].append({'name': parts[2], 'list': False, 'type': parts[1]})
    if fmt not in ('ascii', 'binary_little_endian', 'binary_big_endian'):
        raise ValueError('Nieobslugiwany format PLY: %s' % fmt)
    return fmt, elements


def read_ply_info(path):
    """Szybki odczyt samego naglowka - do pokazania informacji w oknie."""
    with open(path, 'rb') as f:
        head = f.read(65536)
    header, _ = _split_header(head)
    fmt, elements = parse_ply_header(header)
    info = {'format': fmt, 'vertices': 0, 'faces': 0, 'colors': False}
    for el in elements:
        names = [p['name'] for p in el['props']]
        if el['name'] == 'vertex':
            info['vertices'] = el['count']
            info['colors'] = _color_names(names) is not None
        elif el['name'] == 'face':
            info['faces'] = el['count']
    return info


def _color_names(names):
    for c in (('red', 'green', 'blue'), ('r', 'g', 'b'),
              ('diffuse_red', 'diffuse_green', 'diffuse_blue')):
        if all(n in names for n in c):
            return c
    return None


def read_ply(path):
    """Zwraca dict: points [(x,y,z)], colors [(r,g,b)] lub None, faces [[i,j,k,...]]."""
    with open(path, 'rb') as f:
        data = f.read()
    header, body_start = _split_header(data)
    fmt, elements = parse_ply_header(header)

    points, colors, faces = [], None, []

    if fmt == 'ascii':
        tokens = data[body_start:].split()
        t = 0
        for el in elements:
            props = el['props']
            names = [p['name'] for p in props]
            is_vertex = el['name'] == 'vertex'
            is_face = el['name'] == 'face'
            if is_vertex:
                ix, iy, iz = names.index('x'), names.index('y'), names.index('z')
                cn = _color_names(names)
                ic = [names.index(c) for c in cn] if cn else None
                cfloat = cn is not None and props[ic[0]]['type'] in ('float', 'float32', 'double', 'float64')
                if ic:
                    colors = []
            simple = not any(p['list'] for p in props)
            nprops = len(props)
            for _ in range(el['count']):
                if simple:
                    row = tokens[t:t + nprops]
                    t += nprops
                else:
                    row = []
                    for p in props:
                        if p['list']:
                            n = int(tokens[t]); t += 1
                            row.append([int(v) for v in tokens[t:t + n]]); t += n
                        else:
                            row.append(tokens[t]); t += 1
                if is_vertex:
                    points.append((float(row[ix]), float(row[iy]), float(row[iz])))
                    if ic:
                        if cfloat:
                            colors.append(tuple(int(float(row[i]) * 255) for i in ic))
                        else:
                            colors.append(tuple(int(float(row[i])) for i in ic))
                elif is_face:
                    for p, v in zip(props, row):
                        if p['list'] and p['name'] in ('vertex_indices', 'vertex_index'):
                            faces.append(v)
                            break
        return {'points': points, 'colors': colors, 'faces': faces}

    # --- binarne ---
    end = '<' if fmt == 'binary_little_endian' else '>'
    off = body_start
    for el in elements:
        props = el['props']
        names = [p['name'] for p in props]
        is_vertex = el['name'] == 'vertex'
        is_face = el['name'] == 'face'
        if not any(p['list'] for p in props):
            st = struct.Struct(end + ''.join(_PLY_TYPES[p['type']] for p in props))
            size = st.size * el['count']
            chunk = data[off:off + size]
            off += size
            if is_vertex:
                ix, iy, iz = names.index('x'), names.index('y'), names.index('z')
                cn = _color_names(names)
                rows = list(st.iter_unpack(chunk))
                points = [(r[ix], r[iy], r[iz]) for r in rows]
                if cn:
                    ic = [names.index(c) for c in cn]
                    cfloat = props[ic[0]]['type'] in ('float', 'float32', 'double', 'float64')
                    if cfloat:
                        colors = [tuple(int(r[i] * 255) for i in ic) for r in rows]
                    else:
                        colors = [tuple(int(r[i]) for i in ic) for r in rows]
        else:
            for _ in range(el['count']):
                row = []
                for p in props:
                    if p['list']:
                        cf = end + _PLY_TYPES[p['ctype']]
                        n = struct.unpack_from(cf, data, off)[0]
                        off += struct.calcsize(cf)
                        lf = end + _PLY_TYPES[p['itype']] * n
                        row.append(list(struct.unpack_from(lf, data, off)))
                        off += struct.calcsize(lf)
                    else:
                        sf = end + _PLY_TYPES[p['type']]
                        row.append(struct.unpack_from(sf, data, off)[0])
                        off += struct.calcsize(sf)
                if is_face:
                    for p, v in zip(props, row):
                        if p['list'] and p['name'] in ('vertex_indices', 'vertex_index'):
                            faces.append(v)
                            break
                elif is_vertex:  # wierzcholek z lista (rzadkie)
                    points.append((row[names.index('x')], row[names.index('y')], row[names.index('z')]))
    return {'points': points, 'colors': colors, 'faces': faces}


def transform_points(points, settings):
    """Jednostki -> cm, zamiana osi Y-gora -> Z-gora, centrowanie."""
    u = settings['units']
    s = UNIT_SCALE.get(_UNIT_ALIASES.get(u, u), 0.1)
    if settings.get('upAxis') == 'Y':
        pts = [(x * s, -z * s, y * s) for (x, y, z) in points]
    else:
        pts = [(x * s, y * s, z * s) for (x, y, z) in points]
    if settings.get('center') and pts:
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
        cx = (min(xs) + max(xs)) / 2.0
        cy = (min(ys) + max(ys)) / 2.0
        cz = min(zs)  # najnizszy punkt (podloga) na Z=0
        pts = [(x - cx, y - cy, z - cz) for (x, y, z) in pts]
    return pts


def subsample_indices(n, max_count):
    if n <= max_count:
        return range(n)
    step = int(math.ceil(n / float(max_count)))
    return range(0, n, step)


# ---------------------------------------------------------------------------
#  Tworzenie geometrii w Fusion
# ---------------------------------------------------------------------------
def _remove_graphics(comp, gid):
    groups = comp.customGraphicsGroups
    for i in range(groups.count - 1, -1, -1):
        g = groups.item(i)
        if g.id == gid:
            g.deleteMe()


def create_cloud_graphics(comp, pts, cols, settings, gid):
    _remove_graphics(comp, gid)
    idx = subsample_indices(len(pts), settings.get('maxPoints', 2000000))
    flat = []
    for i in idx:
        p = pts[i]
        flat.extend((p[0], p[1], p[2]))

    group = comp.customGraphicsGroups.add()
    group.id = gid
    coords = adsk.fusion.CustomGraphicsCoordinates.create(flat)

    use_colors = settings.get('useColor', True) and cols
    if use_colors:
        clist = []
        for i in idx:
            r, g, b = cols[i]
            clist.extend((max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), 255))
        coords.colors = clist

    pset = group.addPointSet(coords, [],
                             adsk.fusion.CustomGraphicsPointTypes.PointCloudCustomGraphicsPointType, '')
    if use_colors:
        pset.color = adsk.fusion.CustomGraphicsVertexColorEffect.create()
    else:
        pset.color = adsk.fusion.CustomGraphicsSolidColorEffect.create(
            adsk.core.Color.create(30, 140, 255, 255))
    return len(flat) // 3


def create_sketch_points(comp, pts, max_count, name, sketch=None):
    idx = list(subsample_indices(len(pts), max_count))
    if sketch is None:
        sketch = comp.sketches.add(comp.xYConstructionPlane)
        sketch.name = name
    sketch.isComputeDeferred = True
    prog = _ui.createProgressDialog()
    prog.isCancelButtonShown = True
    prog.show(T('prog_title'), T('prog_msg'), 0, len(idx), 0)
    made = 0
    try:
        for k, i in enumerate(idx):
            x, y, z = pts[i]
            sketch.sketchPoints.add(adsk.core.Point3D.create(x, y, z))
            made += 1
            if k % 200 == 0:
                prog.progressValue = k
                adsk.doEvents()
                if prog.wasCancelled:
                    break
    finally:
        sketch.isComputeDeferred = False
        prog.hide()
    return made


def create_mesh_body(comp, design, pts, faces, name):
    tmp = os.path.join(tempfile.gettempdir(), 'pcimport_mesh.obj')
    with open(tmp, 'w') as f:
        for x, y, z in pts:
            f.write('v %.6f %.6f %.6f\n' % (x, y, z))
        for face in faces:
            for k in range(1, len(face) - 1):  # triangulacja wachlarzem
                f.write('f %d %d %d\n' % (face[0] + 1, face[k] + 1, face[k + 1] + 1))
    units = adsk.fusion.MeshUnits.CentimeterMeshUnit
    if design.designType == adsk.fusion.DesignTypes.ParametricDesignType:
        base = comp.features.baseFeatures.add()
        base.startEdit()
        bodies = comp.meshBodies.add(tmp, units, base)
        base.finishEdit()
    else:
        bodies = comp.meshBodies.add(tmp, units)
    for i in range(bodies.count):
        bodies.item(i).name = name
    try:
        os.remove(tmp)
    except Exception:
        pass
    return bodies.count


def _all_cloud_attrs(design):
    """(komponent, atrybut) dla wszystkich chmur: na komponentach i na szkicach-uchwytach."""
    out = []
    for comp in design.allComponents:
        for a in comp.attributes.itemsByGroup(ATTR_GROUP):
            out.append((comp, a))
        for i in range(comp.sketches.count):
            sk = comp.sketches.item(i)
            for a in sk.attributes.itemsByGroup(ATTR_GROUP):
                out.append((comp, a))
    return out


def _attr_path(a):
    try:
        return json.loads(a.value).get('path', a.name)
    except Exception:
        return a.name


def _load_one(comp, a):
    try:
        st = json.loads(a.value)
        if not os.path.isfile(st['path']):
            return False
        ply = read_ply(st['path'])
        pts = transform_points(ply['points'], st)
        create_cloud_graphics(comp, pts, ply['colors'], st, GFX_PREFIX + a.name)
        return True
    except Exception:
        return False


def _find_group(comp, gid):
    cg = comp.customGraphicsGroups
    for i in range(cg.count):
        if cg.item(i).id == gid:
            return cg.item(i)
    return None


def sync_sketch_handles(design):
    """Part Design: widocznosc / usuniecie szkicu-uchwytu steruje chmura."""
    changed = False
    for comp in design.allComponents:
        handles = {}
        for i in range(comp.sketches.count):
            sk = comp.sketches.item(i)
            for a in sk.attributes.itemsByGroup(ATTR_GROUP):
                handles[GFX_PREFIX + a.name] = (sk, a)
        cg = comp.customGraphicsGroups
        for i in range(cg.count - 1, -1, -1):
            g = cg.item(i)
            if g.id.startswith(GFX_PREFIX + 'sk_') and g.id not in handles:
                g.deleteMe()            # szkic usuniety -> usun chmure
                changed = True
        for gid, (sk, a) in handles.items():
            g = _find_group(comp, gid)
            visible = sk.isLightBulbOn
            if g is None and visible:   # np. cofniete usuniecie / wlaczona zarowka
                _load_one(comp, a)
                changed = True
            elif g is not None and g.isVisible != visible:
                g.isVisible = visible
                changed = True
    if changed:
        _app.activeViewport.refresh()


def load_saved_clouds(design):
    """Odtwarza grafike chmur zapamietanych w atrybutach komponentow i szkicow."""
    missing = []
    found = False
    for comp, a in _all_cloud_attrs(design):
        found = True
        if not a.name.startswith('sk_') or adsk.fusion.Sketch.cast(a.parent).isLightBulbOn:
            if not _load_one(comp, a):
                missing.append(_attr_path(a))
    if missing and _ui:
        _ui.messageBox(T('missing') + '\n' + '\n'.join(missing), ADDIN_NAME)
    if found:
        _app.activeViewport.refresh()


# ---------------------------------------------------------------------------
#  Komenda: Import chmury punktow
# ---------------------------------------------------------------------------
class ImportCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = args.command
            cmd.okButtonText = T('ok')
            cmd.setDialogMinimumSize(360, 300)
            inp = cmd.commandInputs

            inp.addBoolValueInput('browse', T('browse'), False, '', False)
            path = inp.addStringValueInput('path', T('file'), '')
            path.isReadOnly = True
            inp.addTextBoxCommandInput('info', T('info'), T('no_file'), 4, True)

            dd = inp.addDropDownCommandInput('units', T('units'),
                                             adsk.core.DropDownStyles.TextListDropDownStyle)
            for u in UNIT_SCALE:
                dd.listItems.add(u, u == 'mm')
            ax = inp.addDropDownCommandInput('upAxis', T('up_axis'),
                                             adsk.core.DropDownStyles.TextListDropDownStyle)
            ax.listItems.add('Z', True)
            ax.listItems.add('Y', False)
            inp.addBoolValueInput('center', T('center'), True, '', False)

            inp.addIntegerSpinnerCommandInput('maxPoints', T('max_points'),
                                              1000, 20000000, 10000, 2000000)
            inp.addBoolValueInput('useColor', T('use_color'), True, '', True)

            inp.addBoolValueInput('sketchPts', T('sketch_pts'), True, '', False)
            sm = inp.addIntegerSpinnerCommandInput('sketchMax', T('sketch_max'),
                                                   10, 50000, 500, 2000)
            sm.isEnabled = False
            mesh = inp.addBoolValueInput('mesh', T('mesh'), True, '', False)
            mesh.isEnabled = False

            lg = inp.addDropDownCommandInput('language', T('language'),
                                             adsk.core.DropDownStyles.TextListDropDownStyle)
            cur = lang_setting()
            for code, label in LANG_CHOICES:
                lg.listItems.add(label, code == cur)

            for h, ev in ((ImportInputChangedHandler(), cmd.inputChanged),
                          (ImportValidateHandler(), cmd.validateInputs),
                          (ImportExecuteHandler(), cmd.execute)):
                ev.add(h)
                _handlers.append(h)
        except Exception:
            _ui.messageBox(T('error') + '\n' + traceback.format_exc())


class ImportInputChangedHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        global _last_dir
        try:
            inp = args.inputs
            changed = args.input
            if changed.id == 'browse':
                dlg = _ui.createFileDialog()
                dlg.title = T('dlg_title')
                dlg.filter = T('dlg_filter')
                if _last_dir:
                    dlg.initialDirectory = _last_dir
                if dlg.showOpen() == adsk.core.DialogResults.DialogOK:
                    fn = dlg.filename
                    _last_dir = os.path.dirname(fn)
                    inp.itemById('path').value = fn
                    try:
                        info = read_ply_info(fn)
                        txt = T('info_fmt', v=info['vertices'], f=info['faces'],
                                c=T('yes') if info['colors'] else T('no'), fmt=info['format'])
                        inp.itemById('mesh').isEnabled = info['faces'] > 0
                        inp.itemById('mesh').value = info['faces'] > 0
                        inp.itemById('useColor').isEnabled = info['colors']
                    except Exception as e:
                        txt = T('read_error', e=e)
                    inp.itemById('info').text = txt
            elif changed.id == 'language':
                label = changed.selectedItem.name
                code = dict((l, c) for c, l in LANG_CHOICES).get(label, 'auto')
                st = load_settings(); st['language'] = code; save_settings(st)
                update_button_names()
                inp.itemById('info').text = T('lang_changed')
            elif changed.id == 'sketchPts':
                inp.itemById('sketchMax').isEnabled = changed.value
        except Exception:
            _ui.messageBox(T('error') + '\n' + traceback.format_exc())


class ImportValidateHandler(adsk.core.ValidateInputsEventHandler):
    def notify(self, args):
        p = args.inputs.itemById('path').value
        args.areInputsValid = bool(p) and os.path.isfile(p)


class ImportExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            inp = args.command.commandInputs
            design = adsk.fusion.Design.cast(_app.activeProduct)
            if not design:
                _ui.messageBox(T('need_design'))
                return
            path = inp.itemById('path').value
            st = {
                'path': path,
                'units': inp.itemById('units').selectedItem.name,
                'upAxis': inp.itemById('upAxis').selectedItem.name,
                'center': inp.itemById('center').value,
                'maxPoints': inp.itemById('maxPoints').value,
                'useColor': inp.itemById('useColor').value,
            }
            ply = read_ply(path)
            if not ply['points']:
                _ui.messageBox(T('no_points'))
                return
            pts = transform_points(ply['points'], st)
            base = os.path.splitext(os.path.basename(path))[0]

            cloud_name = T('sketch_name', name=base)
            handle_sketch = None
            # kazda chmura = osobny komponent w drzewie (mozna ukryc zarowka / usunac)
            try:
                occ = design.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
                comp = occ.component
                comp.name = cloud_name
                key = 'cloud_1'
                shown = create_cloud_graphics(comp, pts, ply['colors'], st, GFX_PREFIX + key)
                comp.attributes.add(ATTR_GROUP, key, json.dumps(st))
            except RuntimeError:
                # Part Design: tylko jeden komponent -> chmura dostaje w drzewie wlasny szkic
                comp = design.rootComponent
                handle_sketch = comp.sketches.add(comp.xYConstructionPlane)
                handle_sketch.name = cloud_name
                key = 'sk_' + str(int(time.time() * 1000))
                shown = create_cloud_graphics(comp, pts, ply['colors'], st, GFX_PREFIX + key)
                handle_sketch.attributes.add(ATTR_GROUP, key, json.dumps(st))

            msg = [T('res_cloud', name=base, n=len(pts), shown=shown)]
            if inp.itemById('sketchPts').value:
                made = create_sketch_points(comp, pts, inp.itemById('sketchMax').value,
                                            cloud_name, handle_sketch)
                msg.append(T('res_sketch', n=made))
            if inp.itemById('mesh').value and inp.itemById('mesh').isEnabled and ply['faces']:
                create_mesh_body(comp, design, pts, ply['faces'], base)
                msg.append(T('res_mesh', n=len(ply['faces'])))

            _app.activeViewport.refresh()
            _app.activeViewport.fit()
            _ui.messageBox('\n'.join(msg), ADDIN_NAME)
        except Exception:
            _ui.messageBox(T('import_error') + '\n' + traceback.format_exc())


# ---------------------------------------------------------------------------
#  Komenda: Usun chmury punktow
# ---------------------------------------------------------------------------
class ClearCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        h = ClearExecuteHandler()
        args.command.execute.add(h)
        _handlers.append(h)


class ClearExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            design = adsk.fusion.Design.cast(_app.activeProduct)
            if not design:
                return
            removed = 0
            for comp in design.allComponents:
                groups = comp.customGraphicsGroups
                for i in range(groups.count - 1, -1, -1):
                    g = groups.item(i)
                    if g.id.startswith(GFX_PREFIX):
                        g.deleteMe()
                        removed += 1
            for comp, a in _all_cloud_attrs(design):
                a.deleteMe()
            _app.activeViewport.refresh()
            _ui.messageBox(T('cleared', n=removed), ADDIN_NAME)
        except Exception:
            _ui.messageBox(T('error') + '\n' + traceback.format_exc())


# ---------------------------------------------------------------------------
#  Komenda: Pokaz / ukryj chmury punktow
# ---------------------------------------------------------------------------
class ToggleCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        h = ToggleExecuteHandler()
        args.command.execute.add(h)
        _handlers.append(h)


class ToggleExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            design = adsk.fusion.Design.cast(_app.activeProduct)
            if not design:
                return
            groups = []
            for comp in design.allComponents:
                cg = comp.customGraphicsGroups
                for i in range(cg.count):
                    g = cg.item(i)
                    if g.id.startswith(GFX_PREFIX):
                        groups.append(g)
            if groups:
                show = not any(g.isVisible for g in groups)
                for g in groups:
                    g.isVisible = show
                for comp, a in _all_cloud_attrs(design):
                    if a.name.startswith('sk_'):
                        adsk.fusion.Sketch.cast(a.parent).isLightBulbOn = show
                sync_sketch_handles(design)
            _app.activeViewport.refresh()
        except Exception:
            _ui.messageBox(T('error') + '\n' + traceback.format_exc())


class CommandTerminatedHandler(adsk.core.ApplicationCommandEventHandler):
    def notify(self, args):
        try:
            design = adsk.fusion.Design.cast(_app.activeProduct)
            if design:
                sync_sketch_handles(design)
        except Exception:
            pass


# ---------------------------------------------------------------------------
#  Automatyczne wczytanie chmur po otwarciu dokumentu
# ---------------------------------------------------------------------------
class DocOpenedHandler(adsk.core.DocumentEventHandler):
    def notify(self, args):
        try:
            doc = args.document
            prod = doc.products.itemByProductType('DesignProductType')
            design = adsk.fusion.Design.cast(prod)
            if design:
                load_saved_clouds(design)
        except Exception:
            pass


# ---------------------------------------------------------------------------
#  Start / stop add-inu
# ---------------------------------------------------------------------------
def _icons():
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resources')
    return d if os.path.isdir(d) else ''


def run(context):
    global _app, _ui
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        defs = _ui.commandDefinitions

        for cid in CMD_IDS:
            old = defs.itemById(cid)
            if old:
                old.deleteMe()

        imp = defs.addButtonDefinition(CMD_IMPORT_ID, T('cmd_import'),
                                       T('cmd_import_tip'),
                                       _icons())
        clr = defs.addButtonDefinition(CMD_CLEAR_ID, T('cmd_clear'),
                                       T('cmd_clear_tip'), _icons())
        h1 = ImportCreatedHandler(); imp.commandCreated.add(h1); _handlers.append(h1)
        h2 = ClearCreatedHandler(); clr.commandCreated.add(h2); _handlers.append(h2)
        tgl = defs.addButtonDefinition(CMD_TOGGLE_ID, T('cmd_toggle'),
                                       T('cmd_toggle_tip'), _icons())
        h4 = ToggleCreatedHandler(); tgl.commandCreated.add(h4); _handlers.append(h4)

        ws = _ui.workspaces.itemById(WORKSPACE_ID)
        for pid in PANEL_IDS:
            panel = ws.toolbarPanels.itemById(pid) if ws else None
            if panel:
                if not panel.controls.itemById(CMD_IMPORT_ID):
                    ctrl = panel.controls.addCommand(imp)
                    ctrl.isPromotedByDefault = True
                    ctrl.isPromoted = True
                if not panel.controls.itemById(CMD_TOGGLE_ID):
                    panel.controls.addCommand(tgl)
                if not panel.controls.itemById(CMD_CLEAR_ID):
                    panel.controls.addCommand(clr)
                break

        h3 = DocOpenedHandler(); _app.documentOpened.add(h3); _handlers.append(h3)
        h5 = CommandTerminatedHandler(); _ui.commandTerminated.add(h5); _handlers.append(h5)

        # jesli add-in startuje przy juz otwartym projekcie
        design = adsk.fusion.Design.cast(_app.activeProduct)
        if design:
            load_saved_clouds(design)
    except Exception:
        if _ui:
            _ui.messageBox('%s %s:\n%s' % (T('start_error'), ADDIN_NAME, traceback.format_exc()))


def stop(context):
    try:
        ws = _ui.workspaces.itemById(WORKSPACE_ID)
        if ws:
            for pid in PANEL_IDS:
                panel = ws.toolbarPanels.itemById(pid)
                if panel:
                    for cid in CMD_IDS:
                        c = panel.controls.itemById(cid)
                        if c:
                            c.deleteMe()
        for cid in CMD_IDS:
            d = _ui.commandDefinitions.itemById(cid)
            if d:
                d.deleteMe()
        _handlers.clear()
    except Exception:
        if _ui:
            _ui.messageBox(T('stop_error') + '\n' + traceback.format_exc())
