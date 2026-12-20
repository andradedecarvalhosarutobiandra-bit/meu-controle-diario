MEU CONTROLE DIÁRIO — EDIÇÃO ONLINE COM CONTA

O QUE ESTA VERSÃO ENTREGA
- Cadastro de usuário e senha (senha armazenada com hash, não em texto puro).
- Login e logout.
- Banco de dados no servidor (PostgreSQL quando DATABASE_URL estiver configurado).
- Cada usuário só acessa os próprios lançamentos.
- Criar, editar e apagar entradas e saídas.
- Relatórios diários, mensais e anuais.
- Exportação CSV e impressão/Salvar como PDF.
- A mesma conta pode ser acessada em diferentes aparelhos pela internet.

IMPORTANTE: O ZIP É O PROJETO, NÃO UM SITE JÁ PUBLICADO.
Para funcionar no celular e computador com a mesma conta, ele precisa ser publicado em um serviço de hospedagem com HTTPS e banco PostgreSQL.
O arquivo render.yaml contém uma configuração inicial para publicação no Render. A disponibilidade, limites e custos do provedor podem mudar; confira os planos antes de publicar.
Antes de uso real:
1. Publique o projeto em hospedagem compatível com Python.
2. Configure DATABASE_URL para um PostgreSQL persistente.
3. Configure SECRET_KEY com uma chave longa, aleatória e privada.
4. Mantenha HTTPS e COOKIE_SECURE=1.
5. Faça backups regulares do banco de dados.

EXECUÇÃO LOCAL PARA TESTE
- Instale Python 3.11 ou superior.
- No terminal, nesta pasta: pip install -r requirements.txt
- Execute: python app.py
- Abra http://127.0.0.1:5000
A execução local serve apenas para testar no mesmo computador; não sincroniza com outros aparelhos.

PRIMEIRO ACESSO
Na tela inicial, clique em "Criar minha conta". Crie um usuário e uma senha com no mínimo 8 caracteres. Depois use os mesmos dados em todos os dispositivos.
