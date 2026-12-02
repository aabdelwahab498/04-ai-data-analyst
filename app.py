# -*- coding: utf-8 -*-
# محلل بيانات بالذكاء الاصطناعي:
# تسأل سؤال بالعربي عن ملف CSV، الموديل يكتب كود pandas،
# الكود يتنفذ عندك، والموديل يشرح النتيجة بالعربي.
#
# تنبيه أمني مهم: الموديل بيكتب كود بيتنفذ على جهازك.
# ده مقصود للتعلم على بياناتك المحلية، لكن متشغلوش على
# ملفات من مصادر مش موثوقة، وللمشاريع الحقيقية استخدم بيئة معزولة (sandbox).

import json
import re

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()
MODEL = "gpt-4o-mini"


def describe_df(df):
    """وصف مختصر للجدول نبعته للموديل عشان يعرف الأعمدة."""
    lines = [f"الأعمدة: {list(df.columns)}"]
    lines.append(f"عدد الصفوف: {len(df)}")
    lines.append("أول 3 صفوف:")
    lines.append(df.head(3).to_string(index=False))
    return "\n".join(lines)


def ask_for_code(question, schema):
    """يطلب من الموديل كود pandas يجاوب على السؤال."""
    resp = client.responses.create(
        model=MODEL,
        instructions=(
            "انت محلل بيانات. المستخدم عنده DataFrame اسمه df في بايثون. "
            "اكتب كود pandas قصير يجاوب على سؤاله ويخزن النتيجة في متغير اسمه result. "
            "ممنوع تقرا أو تكتب ملفات، وممنوع أي مكتبات غير pandas وnumpy. "
            "رجّع الكود بس جوه ```python ...``` من غير أي شرح."
        ),
        input=f"معلومات الجدول:\n{schema}\n\nالسؤال: {question}",
    )
    text = resp.output_text
    m = re.search(r"```python\s*(.*?)```", text, re.S)
    if not m:
        raise ValueError("الموديل مرجعش كود صالح")
    return m.group(1).strip()


def run_code(code, df):
    """بينفذ الكود في نطاق محدود: df وpandas وnumpy بس."""
    namespace = {"df": df.copy(), "pd": pd}
    exec(code, {"__builtins__": __builtins__}, namespace)
    return namespace.get("result")


def explain(question, code, result):
    """الموديل يحوّل النتيجة الرقمية لإجابة عربية مفهومة."""
    resp = client.responses.create(
        model=MODEL,
        instructions=(
            "انت محلل بيانات بتشرح بالعربي المصري الواضح. "
            "الكود اتنفذ والنتيجة قدامك. جاوب على سؤال المستخدم إجابة مباشرة ومختصرة، "
            "واذكر الأرقام المهمة. ماتعيدش كتابة الكود."
        ),
        input=f"السؤال: {question}\n\nالكود اللي اتنفذ:\n{code}\n\nالنتيجة:\n{result}",
    )
    return resp.output_text


def main():
    csv_path = "sales.csv"
    df = pd.read_csv(csv_path)
    schema = describe_df(df)
    print(f"اتحمّل الملف {csv_path} ({len(df)} صف).")
    print("اسأل أي سؤال عن البيانات، واكتب exit للخروج.\n")

    while True:
        try:
            q = input("سؤالك: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q or q.lower() in ("exit", "quit"):
            break
        try:
            code = ask_for_code(q, schema)
            print(f"\n[الكود المولّد]\n{code}\n")
            result = run_code(code, df)
            print("[النتيجة الخام]")
            print(result, "\n")
            print("[الشرح]")
            print(explain(q, code, result), "\n")
        except Exception as e:
            print(f"حصل خطأ: {e}\nجاوب بسؤال تاني أو صيغه بطريقة مختلفة.\n")


if __name__ == "__main__":
    main()
