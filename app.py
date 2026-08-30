import os
import streamlit as st

from rag_engine import ask_rag


st.set_page_config(
    page_title="Üniversite Öğrenci Bilgi Asistanı",
    page_icon="🎓",
    layout="centered"
)


st.title("🎓 Üniversite Öğrenci Bilgi Asistanı")

st.caption(
    "Haliç Üniversitesi yönetmelik ve yönergelerine dayalı "
    "yerel RAG soru-cevap sistemi."
)

st.info(
    "Bu asistan yalnızca sisteme yüklenen üniversite belgelerine "
    "dayanarak cevap üretir ve kullandığı kaynakları gösterir."
)


question = st.text_input(
    "Sorunuzu yazın:",
    placeholder="Örn: Erasmus stajına kimler başvurabilir?"
)


if st.button("Sor", type="primary"):

    if not question.strip():

        st.warning("Lütfen bir soru yazın.")

    else:

        with st.spinner(
            "Belgeler taranıyor ve cevap hazırlanıyor..."
        ):

            try:
                result = ask_rag(question)

            except Exception as error:

                st.error(
                    "Cevap oluşturulurken bir hata oluştu."
                )

                st.exception(error)

                st.stop()


        st.subheader("Cevap")

        with st.container(border=True):
            st.write(result["answer"])


        if result["sources"]:

            st.subheader("Kaynaklar")

            for source in result["sources"]:

                filename = source["source"]

                readable_name = (
                    os.path.splitext(filename)[0]
                    .replace("-", " ")
                    .replace("_", " ")
                    .title()
                )

                st.markdown(
                    f"**📄 {readable_name}**  \n"
                    f"Sayfa: **{source['page']}**"
                )

        else:

            st.caption(
                "Bu cevap için kaynak bilgisi bulunamadı."
            )


st.divider()

st.caption(
    "Local RAG • Foundry Local • SQLite • Streamlit"
)