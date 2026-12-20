# Zed Editor Portable

[Read this in English](README.md)

Este projeto gera um **pacote portátil do [Zed](https://zed.dev/) para Windows** a partir das releases oficiais do Zed. Ele não faz fork nem recompila o editor. Cada pacote é produzido a partir do instalador oficial para Windows publicado em [zed-industries/zed](https://github.com/zed-industries/zed/releases).

O resultado é um arquivo zip que você extrai e executa. Não há assistente de instalação, e os inicializadores incluídos mantêm configurações, extensões e logs em uma pasta local `data`.

## Por que extrair o instalador oficial

Duas abordagens foram avaliadas com os artefatos oficiais atuais para Windows:

1. **Compilar o Zed a partir do código-fonte.** Isso exige Rust, Visual Studio ou MSVC Build Tools, o SDK do Windows, CMake e as etapas de empacotamento do próprio Zed no Windows (ConPTY, CLI, extensão do Explorer, Inno Setup). O processo é lento, sensível a mudanças de toolchain e geraria binários não oficiais.
2. **Extrair o instalador oficial para Windows.** As releases estáveis atuais publicam `Zed-x86_64.exe` e `Zed-aarch64.exe`. Esses arquivos são instaladores Inno Setup 6.4.3, e não arquivos zip. A extração do instalador x86_64 da versão 1.33.0 produz a árvore completa do aplicativo:
   - `Zed.exe`
   - `conpty.dll`
   - `bin/zed.exe` e `bin/zed`
   - `tools/auto_update_helper.exe`
   - `x64/OpenConsole.exe` e `arm64/OpenConsole.exe`
   - arquivos da extensão do Explorer em `appx/`

O Scoop já instala o Zed oficial extraindo esse mesmo instalador. A extração, portanto, obtém os mesmos arquivos que uma instalação normal copiaria, sem compilar o Zed e sem executar a interface do instalador.

**Este projeto extrai o instalador oficial.** Compilar a partir do código-fonte não é necessário para obter uma árvore portátil funcional e só aumentaria a manutenção.

## Versionamento

As versões portáteis usam a versão oficial do Zed mais um dígito extra que identifica o build deste projeto para aquela release.

| Zed oficial | Primeiro build portátil | Novo build da mesma versão oficial |
| --- | --- | --- |
| `1.33.0` | `1.33.0.0` | `1.33.0.1`, `1.33.0.2`, … |

- O dígito extra começa em `0` no primeiro build de uma versão oficial.
- O valor padrão fica no arquivo [`portable-build`](portable-build).
- Use `--portable-build 1` (ou altere `portable-build` para `1`) quando este repositório gerar outro pacote da mesma versão oficial.

Os nomes dos artefatos incluem a versão portátil e a arquitetura, por exemplo:

```text
zed-portable-1.33.0.0-windows-x86_64.zip
zed-portable-1.33.0.0-windows-aarch64.zip
```

## Como o build portátil é produzido

1. Resolver uma release oficial escolhida, ou a release estável mais recente, pela API do GitHub.
2. Baixar o instalador oficial correspondente (`Zed-x86_64.exe` ou `Zed-aarch64.exe`).
3. Conferir o SHA-256 do instalador com o digest publicado pelo GitHub.
4. Extrair o conteúdo do Inno Setup com o [innoextract](https://github.com/crazy-max/innoextract) 1.13.0 fixado, que suporta o formato Inno Setup 6.4.3 usado pelos instaladores atuais do Zed.
5. Juntar os arquivos `{app}` e do diretório de instalação em uma única árvore, no mesmo layout de uma instalação normal do Zed.
6. Verificar se os binários obrigatórios existem e se `Zed.exe` corresponde à arquitetura pedida.
7. Adicionar os inicializadores portáteis, um `data/config/settings.json` padrão com `"auto_update": false`, `VERSION.txt`, `NOTICE.txt` e os arquivos de licença do Zed.
8. Gerar o zip e um arquivo de checksum `.sha256`.

Os binários oficiais são redistribuídos sem modificação. Este projeto é não oficial e não é afiliado à Zed Industries.

## Requisitos

- Python 3.10 ou mais recente
- Acesso de rede ao GitHub
- Windows, ou Linux para empacotar e fazer dry-run

O script de empacotamento roda no Linux e no Windows. Para abrir o editor gerado, é necessário Windows.

O GitHub Actions usa um runner Windows para que o pipeline publicado gere os artefatos reais de Windows.

## Como executar

Na raiz do repositório:

```bash
# Mostrar o plano da release oficial mais recente sem baixar o instalador
python scripts/build_portable.py --version latest --arch all --dry-run

# Empacotar a release oficial x86_64 mais recente como versão portátil <oficial>.0
python scripts/build_portable.py --version latest --arch x86_64

# Empacotar uma versão oficial específica para as duas arquiteturas Windows
python scripts/build_portable.py --version 1.33.0 --arch all

# Gerar de novo a mesma versão oficial com o próximo dígito portátil
python scripts/build_portable.py --version 1.33.0 --arch x86_64 --portable-build 1
```

No PowerShell do Windows:

```powershell
.\scripts\build-portable.ps1 -Version latest -Arch x86_64
.\scripts\build-portable.ps1 -Version 1.33.0 -Arch all -DryRun
```

Os arquivos de saída ficam em `dist/`.

### GitHub Actions

O workflow [`.github/workflows/build-portable.yml`](.github/workflows/build-portable.yml):

- executa testes unitários e um dry-run no Ubuntu
- gera os zips portáteis x86_64 e aarch64 no `windows-latest`
- envia os zips como artefatos do workflow
- publica uma GitHub Release depois de um build bem-sucedido em `main`, ou depois de uma execução manual com **Publish a GitHub Release** ativado

Ele roda em pull requests, pushes para `main` e disparo manual. Pull requests geram os pacotes e não publicam release. Execuções manuais podem escolher a versão oficial, a arquitetura e o dígito do build portátil.

### GitHub Releases

Os pacotes publicados aparecem na página de [Releases](https://github.com/jairbj/zed-editor-portable/releases) deste repositório.

- A tag e o título da release usam a versão portátil, por exemplo `1.33.0.0`.
- Cada release anexa os zips x86_64 e aarch64 e os arquivos de checksum `.sha256`.
- Um push para `main` publica a versão oficial mais recente do Zed usando o dígito extra em [`portable-build`](portable-build).
- Uma execução manual de **workflow_dispatch** publica somente quando `publish_release` está ativado. Use isso para empacotar uma versão oficial específica ou um rebuild posterior, como `1.33.0.1`.
- Se já existir uma release com aquela versão portátil, o workflow não a altera. Incremente `portable-build` ou passe um novo valor de `--portable-build` para publicar outro pacote da mesma versão oficial.

O GitHub só consegue iniciar `workflow_dispatch` depois que este arquivo de workflow estiver no branch padrão. Até lá, o caminho automático de publicação é o push para `main` depois do merge.

## Como usar um pacote portátil

1. Extraia o zip.
2. Abra o Zed com `zed-portable.cmd`.
3. Use `zed-cli.cmd` quando quiser a interface de linha de comando `zed`.

O `zed-portable.cmd` inicia:

```bat
Zed.exe --user-data-dir "%~dp0data"
```

Isso mantém a configuração em `data\config` e os dados do aplicativo, como extensões e logs, em `data\`. Abrir `Zed.exe` diretamente usa as pastas normais do perfil do usuário no Windows.

O Zed ainda não entra em modo portátil só porque existe uma pasta `data`, então use os inicializadores incluídos. A atualização automática vem desligada nas configurações portáteis padrão para o atualizador oficial não substituir esta árvore extraída por uma instalação comum.

## Testes

```bash
python -m unittest discover -s tests -v
```

## Licença

Este repositório mantém os termos de licença originais do Zed. O código-fonte do Zed é licenciado principalmente sob GPL-3.0-or-later, com componentes Apache-2.0 onde indicado.

- [`LICENSE`](LICENSE) resume esses termos e o aviso de copyright upstream
- [`LICENSE-GPL`](LICENSE-GPL) é a GNU General Public License versão 3 de [zed-industries/zed](https://github.com/zed-industries/zed/blob/main/LICENSE-GPL)
- [`LICENSE-APACHE`](LICENSE-APACHE) é o texto da Apache License 2.0 e o aviso `Copyright 2022 - 2025 Zed Industries, Inc.` de [zed-industries/zed](https://github.com/zed-industries/zed/blob/main/LICENSE-APACHE)

Cada pacote portátil inclui os mesmos arquivos de licença e um `NOTICE.txt`. Este projeto é não oficial e não é afiliado à Zed Industries.
