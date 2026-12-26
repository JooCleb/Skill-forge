# Produção por blocos

Usar estes utilitários com Python 3.9 ou superior quando for possível obter os arquivos de áudio. Usar uma pasta privada de trabalho por obra, fora da skill. Manter as chaves de acesso fora dos arquivos de produção.

## Planejamento

Criar obra.json em UTF-8 com o texto exato a narrar. O campo voz deve identificar serviço, modelo, idioma, voz, ritmo, interpretação e versão do glossário. O título nos metadados não é falado automaticamente. Incluir no texto os títulos a pronunciar, uma vez cada. Preservar um campo de origem em cada capítulo para conferência.

```json
{
  "titulo": "As horas da cidade",
  "autor": "Exemplo",
  "voz": "serviço / modelo / voz / pt-BR / 1.0 / glossário 1",
  "capitulos": [
    {"titulo": "A partida", "origem": "p. 7–12", "texto": "A partida. O relógio da estação marcava seis horas."},
    {"titulo": "A chegada", "origem": "p. 13–18", "texto": "A chegada. À noite, o trem avistou a serra."}
  ]
}
```

Executar com o caminho absoluto do diretório desta skill em AUDIO_SKILL. Substituir os números de exemplo pelos limites reais do serviço. Escolher duas pastas novas.

```bash
python3 "$AUDIO_SKILL/scripts/planejar.py" obra.json blocos --limite 2400
python3 "$AUDIO_SKILL/scripts/montar.py" blocos entrega --formatos mp3 m4b
```

O primeiro comando cria plano.json e um TXT por bloco. Contar caracteres depois de qualquer normalização e reservar margem para marcações. Conferir cortes próximos de abreviações, decimais, falas e fórmulas antes da síntese. Se o serviço aceitar apenas o roteiro inteiro, respeitar essa regra e não usar o fracionamento para ele.

## Síntese e retomada

Entre os comandos, gerar a fala com um recurso gratuito e sem consumo de créditos. Ler o conteúdo de cada TXT na ordem do plano. Salvar cada resultado com o mesmo nome base do TXT e a extensão real WAV, MP3, M4A, OGG, AAC, FLAC ou Opus. Nunca renomear HTML ou um link para simular áudio. Guardar o identificador da tarefa, o estado e a duração em um registro separado. Se não puder baixar o resultado, manter o link de reprodução e identificar a limitação. Para retomar, consultar tarefas pendentes antes de reenviar. Conferir o áudio salvo e a correspondência de voz e texto. Reaproveitar blocos idênticos de narração já gerados. Usar as amostras de voz apenas na escolha da voz. Após mudança no roteiro ou no perfil da voz, planejar em outra pasta e comparar os blocos. Não concluir que o nome do arquivo prova fidelidade da fala.

## Montagem

O segundo comando usa FFmpeg e FFprobe. Escolher mp3 para faixas numeradas, m4b para AAC com marcadores ou continuo para MP3 único. Combinar apenas os formatos desejados. Gerar na ordem exata, em mono a 32 kHz e 96 kb/s. Para entrega final com pausas adicionais ou ajuste de volume, tratar as fontes em cópias antes de montar. Manter espaço livre de aproximadamente 230 MB por hora para áudio intermediário mais originais e saídas. Dividir capítulos extremamente longos antes de atingir 4 GB de WAV. Se faltar espaço, montar volumes menores com os títulos e a ordem preservados.

O utilitário recusa blocos ausentes ou ambíguos e confere as durações e posições dos capítulos. Uma falha pode deixar uma pasta parcial. Corrigir a causa, usar outra pasta de saída e só entregar arquivos concluídos. As medidas técnicas não detectam palavras omitidas pela voz.
