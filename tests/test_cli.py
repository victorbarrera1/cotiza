import json
from datetime import date
from decimal import Decimal as D

import pytest

from cotiza import cli
from cotiza.cli import main


def test_nueva_revisar_y_pdf(tmp_path, capsys):
    archivo = tmp_path / "c.yaml"
    assert main(["nueva", str(archivo)]) == 0
    assert main(["nueva", str(archivo)]) == 1  # no pisa sin --forzar
    assert "ya existe" in capsys.readouterr().err

    assert main(["revisar", str(archivo)]) == 0
    salida = capsys.readouterr().out
    assert "Total" in salida and "$1.695.750" in salida

    assert main(["pdf", str(archivo)]) == 0
    assert (tmp_path / "c.pdf").read_bytes().startswith(b"%PDF")
    assert "-> " in capsys.readouterr().out


def test_pdf_con_salida(tmp_path):
    archivo = tmp_path / "c.yaml"
    main(["nueva", str(archivo), "--tipo", "nota_cobro"])
    destino = tmp_path / "pdfs" / "nota.pdf"
    assert main(["pdf", str(archivo), "-o", str(destino)]) == 0
    assert destino.is_file()


def test_revisar_json(tmp_path, capsys):
    archivo = tmp_path / "c.yaml"
    main(["nueva", str(archivo)])
    capsys.readouterr()
    assert main(["revisar", str(archivo), "--json"]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["total"] == "1695750"
    assert datos["moneda"] == "CLP"


def test_uf_hoy(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "valor_uf", lambda f: (D("39727.42"), date(2026, 12, 15)))
    archivo = tmp_path / "u.yaml"
    main(["nueva", str(archivo), "--moneda", "uf"])
    assert f"cotiza pdf {archivo} --uf-hoy" in capsys.readouterr().out
    assert main(["revisar", str(archivo)]) == 1
    assert "--uf-hoy" in capsys.readouterr().err
    assert main(["revisar", str(archivo), "--uf-hoy"]) == 0
    assert "Total en pesos" in capsys.readouterr().out


def test_errores_de_datos(tmp_path, capsys):
    malo = tmp_path / "m.yaml"
    malo.write_text("numero: 1\nemisor: {nombre: E, rut: 1-1}\n", encoding="utf-8")
    assert main(["pdf", str(malo)]) == 1
    err = capsys.readouterr().err
    assert "emisor.rut" in err and "cliente" in err and "items" in err
    assert main(["pdf", str(tmp_path / "no-existe.yaml")]) == 1
    assert "no existe" in capsys.readouterr().err


def test_rut(capsys):
    assert main(["rut", "123456785", "--sin-puntos"]) == 0
    assert capsys.readouterr().out.strip() == "12345678-5"
    assert main(["rut", "12.345.678-9"]) == 1


def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert "cotiza" in capsys.readouterr().out
