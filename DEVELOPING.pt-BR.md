# Notas para desenvolvedores

[Read this in English](DEVELOPING.md)

Estas notas servem para reconstruir os pacotes portáteis. Quem só vai usar o editor deve seguir o [README.pt-BR.md](README.pt-BR.md).

Este repositório não compila o Zed. Ele baixa os instaladores oficiais para Windows em [zed-industries/zed](https://github.com/zed-industries/zed/releases), extrai o conteúdo e adiciona os inicializadores portáteis.

## Versionamento

O dígito extra começa em `0` no arquivo [`portable-build`](portable-build). Aumente esse valor ao publicar outro pacote da mesma versão oficial do Zed.

## Build local

É necessário Python 3.10 ou mais recente. Os scripts rodam no Linux ou no Windows.

```bash
python scripts/build_portable.py --version latest --arch all --dry-run
python scripts/build_portable.py --version latest --arch x86_64
python -m unittest discover -s tests -v
```

No PowerShell do Windows:

```powershell
.\scripts\build-portable.ps1 -Version latest -Arch x86_64
```

Os arquivos de saída ficam em `dist/`.

## GitHub Actions e releases

O workflow [`.github/workflows/build-portable.yml`](.github/workflows/build-portable.yml) executa os testes no Ubuntu e gera os dois zips de Windows no `windows-latest`.

- Pull requests geram os pacotes e não publicam release.
- Um push para `main` publica uma GitHub Release com a versão portátil, como `1.33.0.0`.
- Um agendamento diário às 06:17 UTC consulta somente a release estável mais recente do Zed oficial. Rascunhos, pré-lançamentos, preview e nightly são recusados. Se essa versão estável ainda não tiver uma release portátil publicada, o workflow gera os dois zips de Windows e os publica com o dígito extra de [`portable-build`](portable-build). Se já existir uma release portátil para aquela versão oficial, a execução agendada para sem reconstruir. O GitHub só inicia execuções agendadas depois que este workflow estiver no branch padrão.
- Uma execução manual pode publicar quando **Publish a GitHub Release** estiver ativado. O GitHub só permite isso depois que este workflow estiver no branch padrão.
- Se aquela versão portátil já existir, o workflow não altera a release.
