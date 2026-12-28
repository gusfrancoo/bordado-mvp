# Guia de desenvolvimento do conversor de bordado

## Objetivo e escopo atual

- Comece pela prova de conceito local. Gere uma matriz a partir de uma arte sintética simples e valide o arquivo antes de implementar a interface web.
- O MVP local recebe arte ou foto em PNG/JPEG, mantém a proporção na largura escolhida e entrega a arte preparada, uma prévia dos pontos e uma matriz para download. Preserve as cores das regiões detectadas. A quantidade de cores da origem não é motivo de rejeição e o conversor não impõe redução automática nem oferece um limite manual de cores. A remoção do fundo que chega à borda é opcional. Use `.PES` como formato de teste até confirmar o modelo da máquina e o formato usado na transferência.
- Nesta etapa, execute o serviço em `127.0.0.1`, sem cadastro, autenticação, banco ou histórico. Publicação e acesso remoto ficam para uma etapa própria.
- Leia `PLANO-MVP.md`, os arquivos envolvidos e os contratos implementados. O pedido atual define o escopo. O código e os testes executados definem o estado da implementação.

## Organização e implementação

- Mantenha `web/` e `backend/` no mesmo repositório. Faça mudanças pequenas por responsabilidade. Busque implementação equivalente antes de criar código e preserve alterações locais do usuário.
- No backend, a rota adapta HTTP, valida a entrada e chama o caso de uso. O CLI chama o mesmo caso de uso. Isole a execução do Ink/Stitch em um adaptador. Mantenha regras de imagem e medidas no conversor.
- Declare os contratos de entrada e saída e padronize mensagens de erro. Atualize frontend e backend juntos ao mudar um contrato. Use tipos explícitos, nomes legíveis e comentários que expliquem decisões relevantes.
- No frontend, mantenha a composição das páginas pequena em `web/src/app` e a funcionalidade em `web/src/modules`. Use `partials` para componentes visuais exclusivos de um módulo. Promova componentes a compartilhados quando houver reutilização real.
- Use TypeScript em modo `strict`, `unknown` refinado nas fronteiras, alias `@/`, arquivos e pastas em kebab-case, componentes e tipos em PascalCase e variáveis e funções em camelCase. Em Python, use nomes em snake_case e tipagem nas fronteiras.
- Centralize HTTP no serviço da funcionalidade e use `/api/*` no navegador. Use TanStack Query para as consultas e mutações. Mantenha no componente ou no hook o estado da interface e diferencie carregamento, erro e sucesso. Use Tailwind para layout e estados se estiver adotado. Reserve os estilos globais para tema e estilos base.
- Mantenha o foco visível e a hierarquia de títulos. Valide teclado e responsividade no navegador. Adote dependências e abstrações quando resolverem uma necessidade concreta do escopo.

## Arquivos, Git e validação

- Use desenhos sintéticos para fixtures. Mantenha arquivos de clientes, segredos, `.env` e saídas temporárias fora do Git. Limite o tamanho da imagem recebida e o tempo de execução do conversor. Trate falhas do motor de forma explícita.
- Valide a funcionalidade pelo ponto de entrada normal. Registre separadamente as checagens de código, a leitura do arquivo de bordado, a conferência no Embird e o teste na máquina. Confira medidas, vazados e sequência de cores nos casos pertinentes.
- Faça commits somente quando autorizados. Separe por responsabilidade, use Conventional Commits em inglês e revise `git diff --cached --check` e o conteúdo staged. Push exige solicitação explícita.
- Registre o que funcionou, o que ainda precisa de validação e os arquivos relevantes. Explique o fluxo em português e fundamente o diagnóstico no código e na execução observados.
