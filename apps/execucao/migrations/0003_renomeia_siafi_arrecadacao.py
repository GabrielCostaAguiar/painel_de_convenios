"""Renomeia SiafiReceitaArrecadada -> SiafiArrecadacao (tabela siafi_receita_arrecadada -> siafi_arrecadacao).

Motivo: o BusinessObjects não exporta arquivo com nome acima de 31 caracteres; a fonte passou a se chamar
siafi_arrecadacao (arquivos siafi_receita_arrec_*.csv). A view gold.vw_receita_arrecadada acompanha o rename
da tabela (o PostgreSQL atualiza a dependência sozinho).
"""
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("execucao", "0002_goldreceitaarrecadada"),
    ]

    operations = [
        migrations.RenameModel(old_name="SiafiReceitaArrecadada", new_name="SiafiArrecadacao"),
        migrations.AlterModelTable(name="siafiarrecadacao", table="siafi_arrecadacao"),
    ]
