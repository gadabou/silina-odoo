import re
import unicodedata

# (groupe, ordre d'affichage) par matière, dans l'ordre voulu sur le bulletin.
#   A : ECM, français, anglais, histoire-géographie
#   B : mathématiques, PCT (puis PC), SVT
#   C : EPS
ORDER = {
    'ECM': ('A', 1), 'FR': ('A', 2), 'ANG': ('A', 3), 'HG': ('A', 4),
    'MATH': ('B', 5), 'PCT': ('B', 6), 'PC': ('B', 7), 'SVT': ('B', 8),
    'EPS': ('C', 9),
}


def _norm(text):
    text = unicodedata.normalize('NFD', text or '')
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', ' ', text.lower()).strip()


def _key(code, name):
    """Identifie la matière d'après son code, sinon d'après son nom (accents ignorés)."""
    c, n = _norm(code), _norm(name)
    if c == 'eps' or 'physique et sportive' in n or 'sport' in n:
        return 'EPS'
    if c == 'ecm' or 'civique' in n:
        return 'ECM'
    if c in ('fr', 'francais') or n.startswith('francais') or 'litterature francaise' in n:
        return 'FR'
    if c in ('ang', 'anglais') or 'anglais' in n:
        return 'ANG'
    if c in ('hg', 'histgeo', 'hist geo') or n.startswith('histoire'):
        return 'HG'
    if c in ('math', 'maths') or n.startswith('mathematiques'):
        return 'MATH'
    if c == 'pct' or 'physique chimie technologie' in n:
        return 'PCT'
    if c == 'pc' or n.startswith('physique chimie') or 'sciences physiques' in n:
        return 'PC'
    if c == 'svt' or 'vie et de la terre' in n:
        return 'SVT'
    return None


def migrate(cr, version):
    """Réorganise les groupes de matières du bulletin (collège/lycée).

    A (littéraires) : ECM, français, anglais, histoire-géographie
    B (scientifiques) : mathématiques, PCT, SVT
    C (autres) : EPS

    Les matières sont reconnues par leur code, sinon par leur nom ; les autres matières
    (primaire, livret...) ne sont pas touchées. Idempotent.
    """
    cr.execute("SELECT id, code, name, report_group, sequence FROM silina_subject")
    changed = False
    for sid, code, name, group, seq in cr.fetchall():
        if isinstance(name, dict):  # champ traduisible éventuel
            name = name.get('fr_FR') or name.get('en_US') or next(iter(name.values()), '')
        key = _key(code, name)
        if not key:
            continue
        new_group, new_seq = ORDER[key]
        if (group, seq) != (new_group, new_seq):
            cr.execute("UPDATE silina_subject SET report_group = %s, sequence = %s WHERE id = %s",
                       (new_group, new_seq, sid))
            changed = changed or group != new_group
    if changed:
        # Les totaux par groupe déjà calculés ne correspondent plus aux nouveaux groupes :
        # ils sont supprimés (le bulletin recalcule alors les totaux à partir des lignes).
        # « Recalculer les résultats » dans l'assistant de génération les recrée avec les rangs.
        cr.execute("DELETE FROM silina_period_result_group")
