# bfa-mcp — Motor MCP & Copiloto Financeiro para o BFA

[![MCP](https://img.shields.io/badge/MCP-compatible-5A67D8?logo=anthropic&logoColor=white)](https://modelcontextprotocol.io)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![bfa-mcp MCP server](https://glama.ai/mcp/servers/rasgadocarlos2-jpg/bfa-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rasgadocarlos2-jpg/bfa-mcp)

Arquitectura de referência para **simulação de produtos financeiros, preçário e assistência inteligente** sobre o **Banco de Fomento Angola (BFA)** — banco mais rentável de Angola, com lucro acumulado de 182,26 mil milhões Kz no 3T 2026 (+4,87% homólogo) e 21,27% de todo o lucro do sector bancário angolano, à frente do BAI. 3,2 milhões de clientes, 194 balcões nacionais.

Este repositório é o **núcleo open-source** (Edição Comunitária). A **Implementação Empresarial** — interface dedicada, SLA de preçário, deploy isolado e integração oficial — é disponibilizada em regime de serviços profissionais (ver secção [Edição Comunitária vs. Implementação Empresarial](#edição-comunitária-vs-implementação-empresarial)).

> ⚠ **AVISO DE SEGURANÇA**
>
> Este servidor **não executa operações bancárias reais**. Toda a interacção é **simulação** baseada em informação pública do BFA (preçário v71, BFA Net, BFA App 2.0). Dinheiro, cartões e contas reais nunca são tocados. Para operações reais, usar os canais oficiais do BFA: [BFA Net](https://www.bfanet.ao) ou BFA App 2.0.
>
> Este repositório é **não-oficial** e independente do BFA até existir colaboração formal.

## O que está feito

**34 ferramentas MCP** cobrindo os produtos públicos BFA + **simuladores e explicadores** de produtos de poupança, DP, crédito e títulos, separadas por domínio.

[![CI](https://github.com/rasgadocarlos2-jpg/bfa-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/rasgadocarlos2-jpg/bfa-mcp/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-94%20passing-brightgreen)]()


### Contas & Saldos
| Ferramenta | Função |
|---|---|
| `bfa_list_accounts` | Lista contas particulares ou empresas (ordem, USD, subcontas) |
| `bfa_account_balance` | Saldo e disponível por IBAN |
| `bfa_account_statement` | Extracto dos últimos N dias (até 50 movimentos) |

### Transferências (simulação apenas)
| Ferramenta | Função |
|---|---|
| `bfa_transfer_internal` | Entre contas BFA (grátis) |
| `bfa_transfer_external` | Para outro banco em Kz (1.500 Kz comissão) |
| `bfa_transfer_kwik` | KWiK instantânea (500 Kz) |
| `bfa_transfer_international` | SWIFT em USD (15.000 Kz) — nota sobre correspondência Citibank |
| `bfa_list_simulated_transfers` | Histórico de simulações |

### Cartões
| Ferramenta | Função |
|---|---|
| `bfa_list_cards` | Multicaixa Bluecard, VISA Classic, VISA Gold com limites |
| `bfa_card_details` | Detalhes, limites, validade, estado |

### Multicaixa / Pagamentos
| Ferramenta | Função |
|---|---|
| `bfa_cardless_withdrawal` | Código para levantamento sem cartão (função BFA App) |
| `bfa_pay_service` | Pagar por referência MC (EDEL, ENDE, AGT, INSS, TV Cabo, Unitel) |
| `bfa_list_payment_services` | Códigos de serviços pagáveis |
| `bfa_mobile_recharge` | Carregamento Unitel / Africell / Movicel |

### Câmbio
| Ferramenta | Função |
|---|---|
| `bfa_fx_rates` | Cotações USD/EUR/ZAR/GBP vs AOA |
| `bfa_fx_simulate` | Simula conversão cambial |

### Preçário
| Ferramenta | Função |
|---|---|
| `bfa_list_fees` | Comissões do preçário v71 (em vigor desde 29-05-2026) |
| `bfa_tariff_info` | Versão + data de entrada em vigor + fonte oficial + contagens por categoria |

### Rede
| Ferramenta | Função |
|---|---|
| `bfa_list_branches` | Balcões por região, com filtro Private Banking |

### Empresas (BFA Net Empresas)
| Ferramenta | Função |
|---|---|
| `bfa_prepare_salary_batch` | Preparar lote de salários a partir de JSON |
| `bfa_list_salary_batches` | Lotes simulados |

### Poupança
| Ferramenta | Função |
|---|---|
| `bfa_list_savings_products` | Poupança Clássica, Infantil, USD com taxas |
| `bfa_simulate_savings_growth` | Juros compostos + contribuições mensais |

### Depósitos a Prazo
| Ferramenta | Função |
|---|---|
| `bfa_list_term_deposits` | DP 90/180/365 dias, Kz e USD |
| `bfa_simulate_term_deposit` | Juros no vencimento + penalização antecipada + IAC |

### Crédito
| Ferramenta | Função |
|---|---|
| `bfa_list_credit_products` | Pessoal, Auto, Habitação, Consumo, Tesouraria Empresas |
| `bfa_simulate_loan` | Prestação mensal, juros totais, TAEG, comissões |
| `bfa_amortization_schedule` | Tabela capital/juros mês a mês |
| `bfa_credit_eligibility` | Avaliação indicativa (taxa esforço 35%) |

### Títulos / Investimento
| Ferramenta | Função |
|---|---|
| `bfa_list_securities` | BT, OT em Kz e USD, Unidades de Participação BFA |
| `bfa_simulate_bond_investment` | Rendimento projectado no vencimento |

### Explicador / Recomendação
| Ferramenta | Função |
|---|---|
| `bfa_explain_product` | Explicação pedagógica + quando usar + alternativas |
| `bfa_recommend_product` | Sugere produto por objectivo + horizonte + risco |
| `bfa_compare_products` | Comparação lado-a-lado de 2 produtos |
| `bfa_macro_context` | Taxa BNA + inflação para contextualizar decisões |

## Casos de uso

**Copiloto financeiro — já funciona 100% hoje, sem API oficial:**

> "qual a prestação de crédito habitação para 25M Kz a 20 anos?"
>
> "se eu puser 2.000.000 Kz num DP a 1 ano, quanto rendo líquido depois do IAC?"
>
> "compara DP_AOA_365 com OT_AOA_2Y para 5M Kz a 12 meses"
>
> "sou elegível para crédito pessoal de 2M Kz se ganho 450.000 e devo 80.000?"
>
> "simula poupança: 50.000 iniciais + 30.000/mês durante 24 meses"
>
> "recomenda produto para investir 5M Kz a 12 meses com risco médio"
>
> "explica-me o que é uma Obrigação do Tesouro a 2 anos"
>
> "mostra todas as comissões de transferência do preçário v71"
>
> "quais as cotações USD/AOA hoje no BFA?"
>
> "qual o balcão BFA mais próximo de Benguela com Private Banking?"

**Operacional — requer integração API oficial (Fase 2):**

> "qual o meu saldo nas contas BFA?"
>
> "simula uma transferência KWiK de 50.000 Kz para o 923 000 000"
>
> "prepara lote de salários de 15 funcionários a partir da minha conta empresa"
>
> "simula pagamento da factura ENDE com referência X por 85.000 Kz"

## Porquê este projecto

Hoje, operar com o BFA fora da app oficial significa:
- Login manual na BFA Net para cada consulta
- Transferências em interface web com múltiplos passos
- Sem forma programática de automatizar extractos ou lotes

Com um MCP ligado à API oficial, qualquer assistente (Claude, ChatGPT, Cursor) passaria a executar estas operações em linguagem natural, com todos os controlos de segurança do banco (OAuth 2.0, confirmação forte, limites diários).

Angola ainda não tem Open Banking regulado (ao contrário da UE com PSD2). Zero bancos angolanos têm portal de developers público. Este repositório é a prova de conceito de que o cliente angolano **quer** e **beneficia** destas integrações.

## Edição Comunitária vs. Implementação Empresarial

Este repositório segue um modelo **Open Core**: o motor de cálculo e os contratos das ferramentas são abertos (MIT) para auditoria técnica e transparência; a camada de produto, integração e operação é entregue como implementação empresarial.

| Característica | Núcleo Open-Source (este repo, MIT) | Implementação Empresarial / Piloto BFA |
|---|---|---|
| **Motor de cálculo & 34 tools MCP** | Incluído (base pública) | Incluído + regras internas personalizadas |
| **Interface de utilizador (chat UI)** | Não incluído (requer cliente MCP) | **Interface web dedicada / branding interno** |
| **Actualização de preçário & taxas BNA** | Manual pela comunidade (editar [`config/tariff_v71.json`](config/tariff_v71.json)) | **SLA garantido de actualização contínua, com testes de integridade a cada publicação** |
| **Ambiente & segurança** | Execução local / mock | **Deploy isolado (Docker / on-premise) + auditoria** |
| **Integração API oficial (Fase 2)** | Scaffold preparado | **Integração OAuth 2.0 / sandbox / produção** |
| **Suporte & manutenção** | Best-effort pela comunidade | **SLA contratual + ponto único de contacto** |

**Porquê abrir o núcleo:** uma instituição financeira precisa de auditar o que corre nos seus ambientes. O código base é público (84 testes pytest, validação Pydantic, SQLite com WAL, zero chamadas de rede em modo mock) para que a equipa de segurança possa rever antes de qualquer NDA ou piloto.

Contactos para pilotos, deploy isolado, interface dedicada ou integração oficial:
- **Email:** rasgadocarlos2@gmail.com
- **LinkedIn:** [carlos-rasgado-a97428389](https://www.linkedin.com/in/carlos-rasgado-a97428389/)

Referência de projecto anterior: [angomart-mcp](https://github.com/rasgadocarlos2-jpg/angomart-mcp) e [tupuca-mcp](https://github.com/rasgadocarlos2-jpg/tupuca-mcp).

## Instalação (modo mock)

```bash
git clone https://github.com/rasgadocarlos2-jpg/bfa-mcp.git
cd bfa-mcp
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

Configuração para Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "bfa": {
      "command": "python",
      "args": ["/caminho/completo/para/bfa-mcp/server.py"]
    }
  }
}
```

## Modos

| Modo | Env vars | O que faz |
|---|---|---|
| **MOCK** (default) | `BFA_MODE=mock` | Dados baseados em informação pública do BFA. Útil para dev/demo. Nunca toca em sistemas reais. |
| **OFFICIAL** | `BFA_MODE=official` + `BFA_CLIENT_ID` + `BFA_CLIENT_SECRET` | Pendente. Requer autorização BFA. |

### Perfis de exposição (`BFA_PROFILE`)

| Perfil | Env var | Ferramentas expostas | Caso de uso |
|---|---|---|---|
| **full** (default) | `BFA_PROFILE=full` | 34 ferramentas (inclui simulação de contas, transferências, cartões, pagamentos e salários) | Dev / demo técnica / scaffold completo |
| **copilot** | `BFA_PROFILE=copilot` | 18 ferramentas: crédito, DP, poupança, títulos, câmbio, preçário, rede, aconselhamento e macro | **Piloto comercial** em áreas de balcão, call center ou produto — zero exposição de ferramentas que simulem core banking |

O perfil `copilot` é o perfil recomendado para pilotos institucionais: a equipa de segurança não vê ferramentas a simular geração de códigos Multicaixa ou transferências KWiK, apenas simuladores determinísticos sobre informação pública do preçário.

## Segurança por design

- **Nunca** executa operações irreversíveis sem confirmação explícita
- **Nunca** armazena credenciais reais
- Toda a entrada passa por schemas **Pydantic** antes de qualquer processamento (`validation.py`)
- Persistência em **SQLite** com WAL, Foreign Keys, permissões 600 e índices (`~/.bfa-mcp/state.db`)
- Códigos de levantamento sem cartão gerados com `secrets` (CSPRNG), não `random`
- Audit log mascara IBANs antes de persistir
- `BFA_MODE=official` só arranca com `BFA_OFFICIAL_AUTHORIZED=true` + `BFA_CLIENT_ID` + `BFA_CLIENT_SECRET`
- Todas as transferências / levantamentos / lotes salariais produzem registo marcado `SIMULATED_ONLY`
- Preparado para OAuth 2.0 + PKCE, idempotency keys, rate limits e scope separation quando ligar à API real
- **94 testes pytest** cobrem simuladores, validação, storage, preçário e gate OFFICIAL
- **Preçário externalizado** em [`config/tariff_v71.json`](config/tariff_v71.json): a única fonte de verdade para taxas BNA, IAC, comissões, câmbios e produtos. Actualizar o preçário para v72 ou após alteração BNA é editar este ficheiro — nenhuma linha de código muda

## Qualidade

```bash
pip install -e .
pip install pytest ruff
pytest tests/ -v    # 94 testes
ruff check .        # linting
```

CI corre em Python 3.10, 3.11, 3.12 em cada push / PR.

## Roadmap

- [x] Scaffold com 34 tools + modo mock
- [x] Validação Pydantic centralizada + SQLite + CI (v1.1)
- [x] Separação particulares / empresas
- [x] Simulação de transferências, pagamentos, levantamentos sem cartão, carregamentos
- [x] Preçário v71 integrado
- [ ] Autorização oficial do BFA
- [ ] Implementação real em `bfa_client.py` (OAuth 2.0 + sandbox)
- [ ] Multi-factor authentication flow (Multicaixa confirmation codes)
- [ ] Webhooks para notificações de movimentos
- [ ] Suporte a BFA Net Empresas completo (gestão de utilizadores, perfis de assinatura)
- [ ] Testes de integração contra sandbox oficial quando disponível

## Fontes públicas usadas

- [Site BFA](https://bfa.ao)
- [Preçário particulares v71 (PDF, 29-05-2026)](https://www.bfa.ao/media/8543/bfa-precario_clientes-particulares-e-outros-clientes.pdf)
- [Relatório e Contas 2024](https://www.bfa.ao/media/7049/rc-2024.pdf) e [2025](https://bfa.ao/media/8372/bfa-rc-2025.pdf)
- [Apresentação institucional](https://bfa.ao/media/7682/apresentacao-bfa.pdf)
- [Comunicado parceria Citibank 2026](https://www.bfa.ao/media/8919/comunicado-parceria-estrategica-bfa-e-citibank.pdf)
- [Política privacidade BFA Net Empresas](https://bfa.ao/media/7012/pol-privacidade-bfa-net-empresas.pdf)
- [BFA App 2.0 na App Store](https://apps.apple.com/us/app/id1590186393)

## Licença

MIT. **Não-oficial**. Independente do BFA até haver colaboração formal. Vê [LICENSE](LICENSE).

### Licenciamento & serviços profissionais

O código-fonte base deste repositório é disponibilizado sob licença MIT para fins de avaliação técnica e transparência. Para pilotos institucionais, deploy em ambiente isolado, desenvolvimento de interface dedicada, manutenção contínua de preçários ou integração com APIs oficiais, contactar: **rasgadocarlos2@gmail.com** · [LinkedIn](https://www.linkedin.com/in/carlos-rasgado-a97428389/).
