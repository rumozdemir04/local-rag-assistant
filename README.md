\# Üniversite Öğrenci Bilgi Asistanı



Haliç Üniversitesi yönetmelik ve yönergelerine dayalı, tamamen yerel çalışan bir RAG tabanlı soru-cevap uygulamasıdır.



\## Projenin Amacı



Bu proje, öğrencilerin staj, Erasmus, burs, sınavlar, bütünleme, devam zorunluluğu ve benzeri konularda uzun yönetmelikleri tek tek incelemek yerine doğal dilde soru sorarak bilgiye ulaşmasını sağlar.



Sistem yalnızca yüklenen üniversite belgelerine dayanarak cevap üretir ve kullandığı kaynak belge ile sayfa numarasını gösterir.



\## Kullanılan Teknolojiler



\- Python

\- Microsoft Foundry Local

\- Qwen3 Embedding 0.6B

\- Phi-4 Mini

\- SQLite

\- PyPDF

\- Streamlit

\- Retrieval-Augmented Generation (RAG)



\## Sistem Nasıl Çalışır?



1\. `documents` klasöründeki PDF belgeleri `ingest.py` ile okunur.

2\. Belgeler küçük metin parçalarına ayrılır.

3\. Her parça için embedding oluşturulur.

4\. Metin, kaynak PDF, sayfa numarası ve embedding bilgileri `knowledge.db` adlı SQLite veritabanına kaydedilir.

5\. Kullanıcının sorusu embedding'e dönüştürülür.

6\. Semantic similarity ve kelime tabanlı eşleşmeler kullanılarak ilgili belge parçaları bulunur.

7\. Bulunan bilgiler yerel Phi-4 Mini modeline bağlam olarak gönderilir.

8\. Model yalnızca bu belgelere dayanarak cevap üretir.

9\. Cevabın altında kaynak PDF ve sayfa numarası gösterilir.



\## Proje Dosyaları



\- `app.py` → Streamlit kullanıcı arayüzü

\- `rag\_engine.py` → RAG motoru

\- `ingest.py` → PDF işleme ve veritabanı oluşturma

\- `knowledge.db` → SQLite bilgi bankası

\- `documents/` → Yönetmelik ve yönerge PDF'leri



\## Çalıştırma



PDF'leri veritabanına aktarmak için:



`python ingest.py`



Uygulamayı başlatmak için:



`streamlit run app.py`



\## Örnek Sorular



\- Erasmus stajına kimler başvurabilir?

\- Burs hangi durumlarda kesilir?

\- Staj hangi dönemlerde yapılabilir?

\- Bütünleme sınavına kimler girebilir?

\- Derslere devam zorunluluğu var mı?



\## Projenin Özellikleri



\- Tamamen local çalışır.

\- Birden fazla PDF ile çalışabilir.

\- Semantic ve lexical retrieval kullanır.

\- SQLite tabanlı bilgi bankası kullanır.

\- Kaynak belgeyi ve sayfa numarasını gösterir.

\- Belge dışında bilgi üretimini sınırlandırır.

\- Streamlit tabanlı kullanıcı arayüzüne sahiptir.

