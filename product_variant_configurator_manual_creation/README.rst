Criação manual de variantes no Odoo 16
======================================

Este módulo permite criar somente as combinações de atributos escolhidas
no cadastro do produto. Por exemplo, se uma camiseta tem duas cores e
três tamanhos, é possível criar primeiro apenas a azul no tamanho M.

Migração para o Odoo 18
-----------------------

**Use a versão oficial da OCA no Odoo 18.** Não porte esta adaptação.
O módulo correspondente está em
`OCA/product-variant, branch 18.0 <https://github.com/OCA/product-variant/tree/18.0/product_variant_configurator_manual_creation>`_.
O nome técnico é o mesmo: ``product_variant_configurator_manual_creation``.
No ambiente 18, deixe apenas a versão da OCA no ``addons_path``.
Valide a abertura do assistente e a criação de variantes sem duplicar
combinações existentes em uma cópia migrada.

Instalação e uso no Odoo 16
---------------------------

1. Disponibilize o módulo ``product`` e o
   `configurador da OCA para o 16 <https://github.com/OCA/product-variant/tree/16.0/product_variant_configurator>`_.
   Instale esta extensão a partir da branch ``16.0`` deste repositório.
2. No modelo de produto, escolha a opção de não criar variantes
   automaticamente, adicione os atributos e valores e salve.
3. Quando houver combinações pendentes, clique em **Create Pending Variants**.
   Selecione os valores e confirme em **Create Variants**.

O assistente ignora combinações inválidas e pode reativar variantes
arquivadas. O número de combinações selecionadas não é necessariamente
o número de novos registros.

Origem e licença
----------------

Adaptação para Odoo 16 do código da
`migração da OCA para 18.0 <https://github.com/OCA/product-variant/pull/406>`_
(revisão ``cbd143222e497352e144fe125dac0091a369abdb``).
As duas vistas XML foram adaptadas para o 16. O manifesto conserva
a versão de origem ``18.0.1.0.0``, identificada pelo Odoo 16 como
``16.0.18.0.1.0.0``. Esta cópia não é uma publicação oficial da OCA.

Autores originais: ForgeFlow e Odoo Community Association (OCA).
Contribuidores: Christopher Ormaza e Manuel Regidor.
Licença: AGPL-3.0 ou posterior. Consulte os créditos nos arquivos de origem.
