from app.services.curriculum_import import parse_curriculum_file, parse_teacher_file


def test_curriculum_csv_import_and_relation_code():
    raw = (
        'codigo,texto,tipo,asignatura,grado,nivel,version,codigo_indicador\n'
        'M.4.1.3.,Operar en enteros,destreza,Matemática,Noveno,EGB Superior,2026,I.M.4.1.1.\n'
        'I.M.4.1.1.,Ejemplifica números enteros,indicador,Matemática,Noveno,EGB Superior,2026,\n'
    ).encode()
    rows, errors = parse_curriculum_file('curriculo.csv', raw)
    assert not errors
    assert len(rows) == 2
    assert rows[0].data['code'] == 'M.4.1.3.'
    assert rows[0].indicator_code == 'I.M.4.1.1.'


def test_teacher_csv_import():
    raw = 'nombre,correo,especialidad\nAna Torres,ana@example.edu,Matemática\n'.encode()
    rows, errors = parse_teacher_file('docentes.csv', raw)
    assert not errors
    assert rows[0]['full_name'] == 'Ana Torres'
