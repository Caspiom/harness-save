#!/bin/bash
# Baixa o código-fonte do PyTorch nas marcas das versões de treino do corpus (só tarballs do GitHub, sem submódulos).
cd ~/Projetos/harness-save/dados/corpus/raw
for V in 0.4.0 1.1.0 1.2.0 1.4.0 1.6.0 1.8.0 1.12.0 1.13.0; do
  [ -s pytorch-v$V.tar.gz ] || curl -sL -o pytorch-v$V.tar.gz https://codeload.github.com/pytorch/pytorch/tar.gz/refs/tags/v$V
  echo "v$V $(du -h pytorch-v$V.tar.gz | cut -f1)"
done
