# Zed Editor Portable

[Read this in English](README.md)

Este projeto publica uma **cópia portátil do [Zed](https://zed.dev/) para Windows**. Você baixa um zip, extrai e abre o editor. Não há instalador.

Ele é **não oficial**. Não é feito nem suportado pela Zed Industries. O zip traz os programas oficiais do Zed para Windows, mais alguns inicializadores para as configurações ficarem ao lado do editor.

## Download

1. Abra a [release mais recente](https://github.com/jairbj/zed-editor-portable/releases/latest).
2. Baixe o zip correspondente ao seu PC:
   - A maioria dos computadores Windows: `zed-portable-…-windows-x86_64.zip`
   - Windows em ARM: `zed-portable-…-windows-aarch64.zip`
3. Se quiser conferir o download, cada zip tem um arquivo `.sha256` na mesma página da release.

Para ver se o Windows é x64 ou ARM, abra **Configurações → Sistema → Sobre** e veja **Tipo de sistema**.

## Extrair e executar

1. Extraia o zip para uma pasta em que você possa gravar, como `C:\Apps\Zed` ou um pendrive. Evite `Arquivos de Programas`.
2. Abra essa pasta e dê um duplo clique em `zed-portable.cmd`.
3. Se quiser a linha de comando `zed`, use `zed-cli.cmd`.

Use esses inicializadores. Eles guardam configurações, extensões e logs na pasta `data` ao lado do editor. Abrir `Zed.exe` diretamente usa as pastas normais do usuário no Windows.

A atualização automática vem desligada nas configurações incluídas, para o Zed não substituir esta cópia portátil por uma instalação comum. Para ir a uma versão mais nova, baixe um zip mais recente e extraia. Você pode copiar a pasta `data` antiga para a pasta nova se quiser manter as configurações.

## Números de versão

A versão portátil é a versão oficial do Zed mais um número extra.

| Zed oficial | Primeira release portátil | Novo pacote portátil da mesma versão do Zed |
| --- | --- | --- |
| `1.33.0` | `1.33.0.0` | `1.33.0.1` |

Assim, `1.33.0.0` significa o Zed oficial `1.33.0`, no primeiro pacote portátil dessa versão.

## Licença

O Zed em si é software livre. A maior parte está sob a GNU General Public License versão 3 ou posterior. Algumas partes estão sob a Apache License 2.0. O aviso de copyright dos arquivos Apache é **Copyright 2022 - 2025 Zed Industries, Inc.**

O zip inclui `LICENSE`, `LICENSE-GPL`, `LICENSE-APACHE` e `NOTICE.txt`. Você pode usar, estudar, compartilhar e alterar o Zed sob essas licenças. Este empacotamento portátil é não oficial e não é afiliado à Zed Industries.

Quem for reconstruir ou republicar os pacotes pode ler [DEVELOPING.pt-BR.md](DEVELOPING.pt-BR.md).
