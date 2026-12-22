"""Nomes finais das tabelas SIAFI de receita: as 4 fontes são uma família só (atualizada junta).

siafi_arrecadacao   -> siafi_receita_arrecadada (model SiafiReceitaArrecadada)
siafi_receita_anu   -> siafi_receita_anulada
siafi_receita_recla -> siafi_receita_reclassificada

Só o nome do ARQUIVO do BusinessObjects é curto (limite de 31 caracteres); a fonte e a tabela
usam o nome completo. O PostgreSQL atualiza a view gold.vw_receita_arrecadada sozinho.
"""
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("execucao", "0004_siafi_receita_anu_recla_banco"),
    ]

    operations = [
        migrations.RenameModel(old_name="SiafiArrecadacao", new_name="SiafiReceitaArrecadada"),
        migrations.AlterModelTable(name="siafireceitaarrecadada", table="siafi_receita_arrecadada"),
        migrations.AlterModelTable(name="siafireceitaanulada", table="siafi_receita_anulada"),
        migrations.AlterModelTable(name="siafireceitareclassificada", table="siafi_receita_reclassificada"),
    ]
