import math
import sqlite3
import json
import re

from foundry_local_sdk import Configuration, FoundryLocalManager


# ============================================================
# FOUNDRY LOCAL
# Uygulama boyunca yalnızca bir kez başlatılır.
# ============================================================

config = Configuration(
    app_name="local_rag_assistant"
)

try:
    FoundryLocalManager.initialize(config)
except Exception:
    pass

manager = FoundryLocalManager.instance


# ============================================================
# YARDIMCI FONKSIYONLAR
# ============================================================

def cosine_similarity(a, b):
    dot_product = sum(
        x * y
        for x, y in zip(a, b)
    )

    magnitude_a = math.sqrt(
        sum(x * x for x in a)
    )

    magnitude_b = math.sqrt(
        sum(y * y for y in b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (
        magnitude_a * magnitude_b
    )


def normalize_text(text):
    text = text.lower()

    replacements = {
        "ı": "i",
        "ğ": "g",
        "ü": "u",
        "ş": "s",
        "ö": "o",
        "ç": "c"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = text.replace("-", " ")
    text = text.replace("_", " ")

    text = re.sub(
        r"[^a-z0-9\s]",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def similar_word(a, b):
    if a == b:
        return True

    if len(a) >= 5 and len(b) >= 5:
        return a[:5] == b[:5]

    return False


def lexical_score(question, document):
    q = normalize_text(question)
    d = normalize_text(document)

    stop_words = {
        "mi", "mı", "mu", "mü",
        "var", "nedir", "ne",
        "icin", "bir", "ve", "ile",
        "midir", "mudur", "acaba",
        "hangi"
    }

    question_words = [
        word
        for word in q.split()
        if word not in stop_words
    ]

    document_words = d.split()

    if not question_words:
        return 0.0

    matched_words = 0

    for q_word in question_words:
        if any(
            similar_word(q_word, d_word)
            for d_word in document_words
        ):
            matched_words += 1

    word_score = (
        matched_words
        / len(question_words)
    )

    phrase_bonus = 0.0

    # İki kelimelik ifade bonusu
    for i in range(
        len(question_words) - 1
    ):
        q1 = question_words[i]
        q2 = question_words[i + 1]

        for j in range(
            len(document_words) - 1
        ):
            if (
                similar_word(
                    q1,
                    document_words[j]
                )
                and
                similar_word(
                    q2,
                    document_words[j + 1]
                )
            ):
                phrase_bonus += 0.35
                break

    # Üç kelimelik ifade bonusu
    for i in range(
        len(question_words) - 2
    ):
        q1 = question_words[i]
        q2 = question_words[i + 1]
        q3 = question_words[i + 2]

        for j in range(
            len(document_words) - 2
        ):
            if (
                similar_word(
                    q1,
                    document_words[j]
                )
                and
                similar_word(
                    q2,
                    document_words[j + 1]
                )
                and
                similar_word(
                    q3,
                    document_words[j + 2]
                )
            ):
                phrase_bonus += 0.45
                break

    # Başvuru soruları
    if (
        "basvur" in q
        and "basvur" in d
    ):
        phrase_bonus += 0.75

    if "kimler" in q:
        if (
            "basvur" in d
            or "yararlan" in d
            or "aday" in d
            or "kosul" in d
            or "sart" in d
        ):
            phrase_bonus += 0.50

    return (
        word_score
        + phrase_bonus
    )


def get_important_terms(question):
    """
    Sorudaki ayırt edici kelimeleri çıkarır.
    Örn:
    'Bütünleme sınavına kimler girebilir?'
    -> ['butunleme']
    """

    q = normalize_text(question)

    important_terms = []

    known_terms = [
        "butunleme",
        "erasmus",
        "staj",
        "burs",
        "devam",
        "devamsizlik",
        "mezuniyet",
        "mazeret",
        "sinav",
        "kayit",
        "indirim",
        "engelli"
    ]

    for term in known_terms:
        if term in q:
            important_terms.append(term)

    return important_terms


# ============================================================
# ANA RAG FONKSIYONU
# ============================================================

def ask_rag(question):

    question = question.strip()

    if not question:
        return {
            "answer": "Lütfen bir soru yazın.",
            "sources": []
        }

    # ========================================================
    # 1. SQLITE VERITABANINI OKU
    # ========================================================

    connection = sqlite3.connect(
        "knowledge.db"
    )

    cursor = connection.cursor()

    cursor.execute("""
        SELECT source, page, content, embedding
        FROM documents
    """)

    rows = cursor.fetchall()

    connection.close()

    if not rows:
        return {
            "answer": (
                "Bilgi bankasında doküman bulunamadı."
            ),
            "sources": []
        }

    sources = []
    pages = []
    documents = []
    document_embeddings = []

    for (
        source,
        page,
        content,
        embedding_json
    ) in rows:

        sources.append(source)
        pages.append(page)
        documents.append(content)

        document_embeddings.append(
            json.loads(
                embedding_json
            )
        )

    # ========================================================
    # 2. EMBEDDING MODELI
    # ========================================================

    embedding_model = (
        manager.catalog.get_model(
            "qwen3-embedding-0.6b"
        )
    )

    embedding_model.download()
    embedding_model.load()

    embedding_client = (
        embedding_model
        .get_embedding_client()
    )

    query_response = (
        embedding_client
        .generate_embedding(
            question
        )
    )

    query_embedding = (
        query_response
        .data[0]
        .embedding
    )

    # ========================================================
    # 3. TÜM CHUNK'LARI PUANLA
    # ========================================================

    all_results = []

    for i, document_embedding in enumerate(
        document_embeddings
    ):

        semantic_score = cosine_similarity(
            query_embedding,
            document_embedding
        )

        content_score = lexical_score(
            question,
            documents[i]
        )

        source_score = lexical_score(
            question,
            sources[i]
        )

        final_score = (
            semantic_score * 0.60
            + content_score * 0.35
            + source_score * 0.05
        )

        all_results.append(
            (
                final_score,
                semantic_score,
                content_score,
                documents[i],
                sources[i],
                pages[i]
            )
        )

    # ========================================================
    # 4. EN ALAKALI PDF'YI BUL
    # ========================================================

    source_results = {}

    for result in all_results:

        source = result[4]

        if source not in source_results:
            source_results[source] = []

        source_results[source].append(
            result
        )

    source_scores = {}

    for (
        source,
        results
    ) in source_results.items():

        results.sort(
            key=lambda item: item[0],
            reverse=True
        )

        best_chunks = results[:3]

        average_score = (
            sum(
                item[0]
                for item in best_chunks
            )
            / len(best_chunks)
        )

        # Dosya adının soruyla eşleşmesine
        # küçük ek bonus
        filename_bonus = lexical_score(
            question,
            source
        )

        source_scores[source] = (
            average_score
            + filename_bonus * 0.10
        )

    best_source = max(
        source_scores,
        key=source_scores.get
    )

    # ========================================================
    # 5. SEÇİLEN PDF İÇİN CHUNK'LARI SIRALA
    # ========================================================

    scores = [
        result
        for result in all_results
        if result[4] == best_source
    ]

    scores.sort(
        key=lambda item: item[0],
        reverse=True
    )

    # ========================================================
    # 6. GÜÇLÜ ANAHTAR KELİME KONTROLÜ
    # ========================================================

    important_terms = (
        get_important_terms(question)
    )

    exact_matches = []

    if important_terms:

        for result in scores:

            document_norm = normalize_text(
                result[3]
            )

            matches = sum(
                1
                for term in important_terms
                if term in document_norm
            )

            if matches > 0:
                exact_matches.append(
                    (
                        matches,
                        result
                    )
                )

        exact_matches.sort(
            key=lambda item: (
                item[0],
                item[1][0]
            ),
            reverse=True
        )

    if exact_matches:

        top_results = [
            item[1]
            for item in exact_matches[:3]
        ]

    else:

        top_results = scores[:3]

    # ========================================================
    # 7. CONTEXT
    # ========================================================

    context = "\n\n---\n\n".join(
        result[3]
        for result in top_results
    )

    embedding_model.unload()

    # ========================================================
    # 8. CHAT MODELI
    # ========================================================

    chat_model = (
        manager.catalog.get_model(
            "phi-4-mini"
        )
    )

    chat_model.download()
    chat_model.load()

    chat_client = (
        chat_model.get_chat_client()
    )

    chat_client.settings.temperature = 0.0
    chat_client.settings.max_tokens = 130
    chat_client.settings.top_p = 0.8

    # ========================================================
    # 9. PROMPT
    # ========================================================

    messages = [
        {
            "role": "system",
            "content": (
                "Sen Haliç Üniversitesi öğrencileri "
                "için çalışan bir üniversite mevzuatı "
                "soru-cevap asistanısın. "

                "Sana verilen belge parçalarını "
                "dikkatlice oku. "

                "Kullanıcının sorusunu yalnızca "
                "verilen belge parçalarındaki "
                "bilgilere dayanarak cevapla. "

                "Belgede olmayan bilgi, oran, tarih "
                "veya koşul uydurma. "

                "Belge parçalarındaki bilgileri "
                "birleştirebilirsin, ancak belgede "
                "olmayan yeni bir kural veya koşul "
                "ekleme. "

                "Soruyla ilgisi olmayan hükümleri "
                "cevaba dahil etme. "

                "Kullanıcı 'kimler başvurabilir' "
                "diye sorarsa yalnızca ilgili "
                "uygunluk ve başvuru koşullarını "
                "açıkla. "

                "Kullanıcı 'hangi durumlarda' diye "
                "sorarsa yalnızca ilgili durumları "
                "özetle. "

                "Cevabı Türkçe ver. "
                "En fazla iki kısa ve tamamlanmış "
                "cümle kullan. "
                "Aynı bilgiyi tekrar etme. "

                "Eğer verilen parçalar soruyu "
                "cevaplamak için gerçekten yeterli "
                "değilse yalnızca "
                "'Bu bilgi belgelerde bulunamadı.' "
                "yaz."

                "\n\nBELGE PARCALARI:\n"
                f"{context}"
            )
        },
        {
            "role": "user",
            "content": question
        }
    ]

    # ========================================================
    # 10. CEVABI ÜRET
    # ========================================================

    answer_parts = []

    for chunk in (
        chat_client
        .complete_streaming_chat(
            messages
        )
    ):

        if not chunk.choices:
            continue

        content = (
            chunk
            .choices[0]
            .delta
            .content
        )

        if content:
            answer_parts.append(
                content
            )

    chat_model.unload()

    answer = "".join(
        answer_parts
    ).strip()

    if not answer:
        answer = (
            "Bu bilgi belgelerde bulunamadı."
        )

    # ========================================================
    # 11. KAYNAKLAR
    # ========================================================

    source_list = []
    seen = set()

    for result in top_results:

        source = result[4]
        page = result[5]

        key = (
            source,
            page
        )

        if key in seen:
            continue

        source_list.append(
            {
                "source": source,
                "page": page
            }
        )

        seen.add(key)

    # ========================================================
    # 12. STREAMLIT'E DÖNDÜR
    # ========================================================

    return {
        "answer": answer,
        "sources": source_list
    }