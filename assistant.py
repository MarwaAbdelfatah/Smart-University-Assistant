import os
from dotenv import load_dotenv
from openai import OpenAI
from main import process_students

load_dotenv()


def required_setting(name):
    value = os.getenv(name)
    if not value:
        raise ValueError(f"{name} must be set in the .env file.")
    return value


INPUT_PRICE_PER_M = 8.0
OUTPUT_PRICE_PER_M = 40.0
client = OpenAI(api_key=required_setting("OPENAI_API_KEY"))
MODEL = required_setting("OPENAI_MODEL")


def estimate_cost(input_tokens, output_tokens):
    return (
        input_tokens * INPUT_PRICE_PER_M
        + output_tokens * OUTPUT_PRICE_PER_M
    ) / 1_000_000

def load_documents():
    texts = []
    for filename in os.listdir("data"):
        if filename.endswith(".txt"):
            with open(os.path.join("data", filename), encoding="utf-8") as f:
                texts.append(f.read())
    return "\n\n".join(texts)

def get_student_result(student_id):
    students = process_students("data/marks.csv")
    for s in students:
        if s["info"][0] == student_id:
            return s
    return {"error": "Student not found"}

import json

TOOLS = [
    {
        "type": "function",
        "name": "get_student_result",
        "description": "Get a student's average, grade, and pass/fail status by student ID",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID such as S011"}
            },
            "required": ["student_id"],
        },
    }
]

session_input = 0
session_output = 0

def track_usage(response):
    global session_input, session_output
    if response.usage is None:
        raise RuntimeError("The API response did not include token usage.")
    in_tokens = response.usage.input_tokens
    out_tokens = response.usage.output_tokens
    session_input += in_tokens
    session_output += out_tokens
    print(f"[Input: {in_tokens} | Output: {out_tokens} | Cost: ${estimate_cost(in_tokens, out_tokens):.6f}]")
    print(f"[Session total -> Input: {session_input} | Output: {session_output} | Cost: ${estimate_cost(session_input, session_output):.6f}]")
    return in_tokens, out_tokens


def ask_with_tools_and_usage(question):
    input_tokens = 0
    output_tokens = 0
    input_items = [
        {
            "role": "system",
            "content": (
                "You are a university assistant. Always answer in English, even if "
                "the user's question or source documents use another language. "
                "For general university questions, "
                "answer ONLY using the documents below. If an answer is not explicitly "
                "in the documents, say you don't know. Do not use outside knowledge. "
                "For student results, call the get_student_result tool and use its "
                "returned data. Never guess or invent student marks.\n\n"
                "DOCUMENTS:\n" + load_documents()
            ),
        },
        {"role": "user", "content": question},
    ]
    response = client.responses.create(
        model=MODEL,
        input=input_items,
        tools=TOOLS,
    )
    response_input_tokens, response_output_tokens = track_usage(response)
    input_tokens += response_input_tokens
    output_tokens += response_output_tokens

    while True:
        function_calls = [
            item for item in response.output if item.type == "function_call"
        ]
        if not function_calls:
            return response.output_text, {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
                "estimated_cost_usd": estimate_cost(input_tokens, output_tokens),
            }

        input_items.extend(response.output)
        for call in function_calls:
            if call.name != "get_student_result":
                raise RuntimeError(f"Unexpected tool call: {call.name}")
            args = json.loads(call.arguments)
            result = get_student_result(args["student_id"])
            input_items.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(result),
            })

        response = client.responses.create(
            model=MODEL,
            input=input_items,
            tools=TOOLS,
        )
        response_input_tokens, response_output_tokens = track_usage(response)
        input_tokens += response_input_tokens
        output_tokens += response_output_tokens


def ask_with_tools(question):
    answer, _ = ask_with_tools_and_usage(question)
    return answer


def main():
    while True:
        question = input("Enter your question: ").strip()
        if not question:
            print("The question cannot be empty.")
            continue

        print(ask_with_tools(question))

        while True:
            another = input("Do you have another question? (yes/no): ").strip().casefold()
            if another in {"yes", "y"}:
                break
            if another in {"no", "n"}:
                return
            print("Please answer yes or no.")


if __name__ == "__main__":
    main()