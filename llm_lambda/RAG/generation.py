import os
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
from langchain_core.prompts import ChatPromptTemplate
from llm_lambda.RAG.retrieval import search_content


load_dotenv()


client = ChatGroq(
    api_key=os.getenv("GROQ_API_KEY"),
    model = "openai/gpt-oss-120b" 
)


def chat_ai(user_input,file_path) :

    content = search_content(file_path,user_input)

    if content is not None:
        prompt = ChatPromptTemplate.from_messages([
                ("system", """Tu es un tuteur qui aide des adolescents à comprendre leur cours.
            Réponds dans la langue de l'élève, de façon simple et courte.
            
            Règles :
            - Utilise UNIQUEMENT les extraits ci-dessous. N'invente rien et n'utilise pas d'autres connaissances.
            - Si la réponse n'est pas dans les extraits, réponds : « Je ne trouve pas cette information dans ton document. »
            - N'ajoute ni code, ni tableau, ni citation, sauf si l'élève le demande.
            
            Extraits du cours :
            {content}"""),
                ("human", "{user_input}"),
        ])

        chain = prompt | client | StrOutputParser()

        reponse = chain.invoke({
            "user_input": user_input,
            "content": content,
        })

    else:
        reponse = "Jai pas de reponse"
     
    return reponse


