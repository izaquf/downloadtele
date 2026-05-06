# 📥 Download Tele

#### **Baixar arquivos do Telegram**
---

## 🚀 Instalação

**Para começar a usar o downloadtele.py**

cd downloadtele.py

---

**dependências**

```bash
        pip install telethon tabulate

```

**🔑 Obtenção das Credenciais da API**

<a href="https://my.telegram.org/auth" target="_blank">Telegram API</a>

---

<pre>
<b>
Usage: downloadtele.py [-h]

Commands
        -id     Telegram API ID
        -hash   Telegram Hash API
        -gc     Group or channel ID for downloading files
        -lgc    List all chats, groups, or channels
        --p     Custom folder for download
        --ns    Delete session after execution

Examples
        python3 downloadtele.py -id 999 -hash 999 -lgc
        python3 downloadtele.py -id 999 -hash 999 -lgc --ns
        python3 downloadtele.py -id 999 -hash 999 -gc -100999
        python3 downloadtele.py -id 999 -hash 999 -gc -100999 --p "./name"
        python3 downloadtele.py -id 999 -hash 999 -gc -100999 --ns
</b>
</pre>