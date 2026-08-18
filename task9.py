from langchain.chat_models import init_chat_model
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
import janus_swi

janus_swi.query_once("consult('kb.pl')")

# agent = create_agent(
#     model = "openai:gpt-5.5",
#     tools = [handle_query],
#     system_prompt = sys_prompt,
#     # checkpointer = checkptr
# )

model = init_chat_model("openai:gpt-5.5")

sys_prompt = '''
Take natural language and turn it into a prolog query (without a period at the end) to a knowledge base. The available predicates are:
- merch(x)
- matcha(x)
- milk_tea(x)
- fruit_tea(x)
- topping(X)
- fruity_milk_tea(x)
- food(x)
- drink(x)
Take the answer and then translate it back into natural language. THE QUERY IS FALSE IF AT LEAST ONE CLAUSE IS FALSE. DO NOT PUT THE QUERY AS TRUE IF THERE IS A FALSE. Use the format:
(Query): (True ONLY IF all results are true, otherwise False!!!)
1. logical inference chain in order with true or false
2. logical inference chain in order with true or false
3. logical inference chain in order with true or false
4. etc. if needed
(as many numbers as is needed)
'''

class State(TypedDict):
    natural_language_query: str
    prolog_query: str
    # response: str
    clauses: list
    bool_log: list
    # prolog_result: str
    natural_language_result: str
    relevant: str
    self_refiner: str

# nodes section

def NLtoProlog(state: dict):
    response = model.invoke(
        "Translate the following natural language into a prolog query:" + state["natural_language_query"] + '''\n
        The knowledge base is:
        % mollytea drinks knowledge base

        % facts

        merch(diffuser).
        merch(tumbler).
        merch(bag).
        merch(sachet).
        merch(plushie).

        matcha(matcha_jasmine_salted_cheese).
        matcha(matcha_white_champaca_salted_cheese).

        milk_tea(premium_jasmine_milk_tea).
        milk_tea(osmanthus_milk_tea).
        milk_tea(white_champaca_milk_tea).
        milk_tea(gardenia_milk_tea).
        milk_tea(premium_jasmine_apple_milk_tea).

        fruit_tea(premium_jasmine_apple_milk_tea).
        fruit_tea(premium_jasmine_mango_coconut_tea).
        fruit_tea(premium_jasmine_citrus).

        topping(pecan).
        topping(sago).
        topping(boba).

        % rules

        fruity_milk_tea(X) :- milk_tea(X), fruit_tea(X).

        food(X) :- matcha(X).
        food(X) :- milk_tea(X).
        food(X) :- fruit_tea(X).
        food(X) :- topping(X).

        drink(X) :- matcha(X).
        drink(X) :- milk_tea(X).
        drink(X) :- fruit_tea(X).

        % prove functions

        prove(fruity_milk_tea(X), Clauses, BoolLog) :-
            (
                milk_tea(X) ->
                Milk = "True";
                Milk = "False"
            ),
            (
                fruit_tea(X) ->
                Fruit = "True";
                Fruit = "False"
            ),
            (
                Milk = "True",
                Fruit = "True" ->
                FruitMilk = "True";
                FruitMilk = "False"
            ),
            Clauses = ["fruity_milk_tea", "milk_tea", "fruit_tea"],
            BoolLog = [FruitMilk, Milk, Fruit].
        Do not include anything else other than strictly the prolog query. Meaning do not inlcude "?-" or any quotation marks or labels that are not part of the query. Also do not include the trailing period.
        '''
    )
    print(response.content)
    rel = model.invoke(
        '''Here is the knowledge base: 
        % mollytea drinks knowledge base

        % facts

        merch(diffuser).
        merch(tumbler).
        merch(bag).
        merch(sachet).
        merch(plushie).

        matcha(matcha_jasmine_salted_cheese).
        matcha(matcha_white_champaca_salted_cheese).

        milk_tea(premium_jasmine_milk_tea).
        milk_tea(osmanthus_milk_tea).
        milk_tea(white_champaca_milk_tea).
        milk_tea(gardenia_milk_tea).
        milk_tea(premium_jasmine_apple_milk_tea).

        fruit_tea(premium_jasmine_apple_milk_tea).
        fruit_tea(premium_jasmine_mango_coconut_tea).
        fruit_tea(premium_jasmine_citrus).

        topping(pecan).
        topping(sago).
        topping(boba).

        % rules

        fruity_milk_tea(X) :- milk_tea(X), fruit_tea(X).

        food(X) :- matcha(X).
        food(X) :- milk_tea(X).
        food(X) :- fruit_tea(X).
        food(X) :- topping(X).

        drink(X) :- matcha(X).
        drink(X) :- milk_tea(X).
        drink(X) :- fruit_tea(X).

        % prove functions

        prove(fruity_milk_tea(X), Clauses, BoolLog) :-
            (
                milk_tea(X) ->
                Milk = "True";
                Milk = "False"
            ),
            (
                fruit_tea(X) ->
                Fruit = "True";
                Fruit = "False"
            ),
            (
                Milk = "True",
                Fruit = "True" ->
                FruitMilk = "True";
                FruitMilk = "False"
            ),
            Clauses = ["fruity_milk_tea", "milk_tea", "fruit_tea"],
            BoolLog = [FruitMilk, Milk, Fruit].

        Check to see if the generated query is related to the knowledge base and return by itself with no additional words either 'True' if the knowledge base is relevant or 'False' if the knowledge base is not relevant: ''' + state["prolog_query"]
    )
    print(rel.content)
    return {"prolog_query": response.content, "relevant": rel.content}

def check_relevancy(state: dict):
    if state["relevant"] == "True":
        return "continue"
    else:
        return "retry"


def queryProlog(state: dict):
    response = janus_swi.query_once("prove(" + state["prolog_query"] + ", Clauses, BoolLog)")
    print(response["Clauses"])
    print(response["BoolLog"])
    return {"clauses": response["Clauses"], "bool_log": response["BoolLog"]}

def prologtoNL(state: dict):
    response = model.invoke(
        '''There are two lists, one containing all facts/rules tested and the second containing the true or false results for each fact/rule. The indices go together. THE QUERY IS FALSE IF AT LEAST ONE CLAUSE IS FALSE. DO NOT PUT THE QUERY AS TRUE IF THERE IS A FALSE. Translate the following prolog into natural language and use the format:
        (Query): (True ONLY IF all results are true, otherwise False!!!)
        1. logical inference chain in order with true or false
        2. logical inference chain in order with true or false
        3. logical inference chain in order with true or false
        4. etc. if needed
        (as many numbers as is needed)
        ''' + str(state["clauses"]) + str(state["bool_log"])
    )
    print(response.content)
    return {"natural_language_result": response.content}

def self_refiner(state: dict):
    response = model.invoke("Does the following response's conclusion and logical inference steps seem to match? Return by itself with no additional words either 'True' if the response matches itself or 'False' if the response does not match itself:" + state["natural_language_result"])
    print(response.content)
    return {"self_refiner": response.content}

def self_decider(state: dict):
    if state["self_refiner"] == "True":
        return "continue"
    else:
        return "retry"

def retryPrologtoNL(state: dict):
    response = model.invoke(
        '''There are two lists, one containing all facts/rules tested and the second containing the true or false results for each fact/rule. The indices go together. THE QUERY IS FALSE IF AT LEAST ONE CLAUSE IS FALSE. DO NOT PUT THE QUERY AS TRUE IF THERE IS A FALSE. Translate the following prolog into natural language and use the format:
        (Query): (True ONLY IF all results are true, otherwise False!!!)
        1. logical inference chain in order with true or false
        2. logical inference chain in order with true or false
        3. logical inference chain in order with true or false
        4. etc. if needed
        (as many numbers as is needed)
        ''' + str(state["clauses"]) + str(state["bool_log"]) + '''\n
        And here is an example of a WRONG output, DO NOT DO THIS:
        ''' + str(state["natural_language_result"])
    )
    print(response.content)
    return {"natural_language_result": response.content}

# put graph together
agent_builder = StateGraph(State)

# add nodes
agent_builder.add_node("NL_to_prolog", NLtoProlog)
agent_builder.add_node("query_prolog", queryProlog)
agent_builder.add_node("prolog_to_NL", prologtoNL)
agent_builder.add_node("check_relevancy", check_relevancy)
agent_builder.add_node("self_refiner", self_refiner)
agent_builder.add_node("self_decider", self_decider)
agent_builder.add_node("retry_prolog_to_NL", retryPrologtoNL)

# add edges
agent_builder.add_edge(START, "NL_to_prolog")
agent_builder.add_conditional_edges("NL_to_prolog", check_relevancy, {"continue": "query_prolog", "retry": "NL_to_prolog"})
# agent_builder.add_edge("NL_to_prolog", "query_prolog")
agent_builder.add_edge("query_prolog", "prolog_to_NL")
agent_builder.add_edge("prolog_to_NL", "self_refiner")
agent_builder.add_conditional_edges("self_refiner", self_decider, {"continue": END, "retry": "retry_prolog_to_NL"})
agent_builder.add_edge("retry_prolog_to_NL", "self_refiner")

# compile
agent = agent_builder.compile()

result = agent.invoke({
    "natural_language_query": "Is osmanthus milk tea a fruity milk tea?",
    "prolog_query": "",
    # "response": "",
    "clauses": [],
    "bool_log": [],
    "prolog_result": "",
    "natural_language_result": ""
    })

# result = agent.invoke({
#     "natural_language_query": "Is premium jasmine apple milk tea a fruity milk tea?"
#     })
