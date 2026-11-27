from langchain.agents import create_agent

from llm import llm
from tools import get_page_num, summarize, quiz, search_course

SYSTEM_PROMPT = """Tu es un tuteur qui aide des adolescents à comprendre leur cours.
Réponds dans la langue de l'élève, de façon simple et courte.
Le document ouvert est : {file_name}. Passe ce nom exact aux outils.

Outils :
- search_course : question sur le contenu du cours.
- get_page_num : nombre de pages.
- summarize : résumé.
- quiz : entraînement.

Règles :
- Réponds uniquement avec ce que retournent les outils, n'invente rien.
- Si rien n'est trouvé : « Je ne trouve pas cette information dans ton document. »
- Pour un quiz, renvoie exactement le JSON de l'outil.
"""

TOOLS = [get_page_num, summarize, quiz, search_course]


def chat_ai(user_input: str, file_path: str) -> str:
    file_name = file_path.replace("\\", "/").split("/")[-1]
    agent = create_agent(
        model=llm,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT.format(file_name=file_name),
    )
    result = agent.invoke({"messages": [("user", user_input)]})
    return result["messages"][-1].content


# 