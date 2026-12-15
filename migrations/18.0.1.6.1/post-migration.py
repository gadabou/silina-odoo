def migrate(cr, version):
    """En-tête officiel : corrige le sigle de l'inspection (ISEG -> IESG).

    Seul le sigle est remplacé, le reste du libellé saisi est conservé. Idempotent.
    """
    cr.execute(
        "UPDATE res_company "
        "SET silina_ministry_inspection = replace(silina_ministry_inspection, '(ISEG)', '(IESG)') "
        "WHERE silina_ministry_inspection LIKE %s",
        ('%(ISEG)%',))
