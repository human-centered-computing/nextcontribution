# NextContribution: yerel ekleme ve görüntüleme

## 1. Katkı ekleme

NextContribution mevcut `POST /api/v1/contributions` servisini kullanır. İstemci serbestçe bir kullanıcı adına kayıt açamaz: NextID etkinse yükleyen, oturumun doğrulanmış kişisi olmalı ve `nextcontribution.create` yetkisini taşımalıdır. Katkıyı yükleyen kişiyle işi yapanların kimliği ayrı tutulur. Aynı olay kimliğiyle yeniden gelen istek, ikinci katkı oluşturmaz.

GitHub emek hattı bununla aynı şey değildir. Kaynak bilgi, HCC deposunun `main` dalına gerçekten birleşmiş PR’dan doğrulanır. Birleşme zamanı Türkiye saatine göre yıla çevrilir; GitHub’da PR’ı açan, birleştiren ve varsa puanı veren ayrı rollerdir. Yazar alanındaki ad değil, doğrulanmış GitHub kullanıcı kimliği kullanılır. Webhook, puan üretmez; kayıt yetkili kişi puan verene kadar beklemede kalır. Bu otomatik kaynağın yerel katkı listesine aktarımı henüz bağlanmamıştır.

## 2. Katkı görüntüleme

- `GET /api/v1/contributions`: kayıt listesi.
- `GET /api/v1/contributions/{contributionId}`: seçilen kaydın ayrıntısı.
- `GET /api/v1/contributions/summary`: mevcut katkı kayıtlarının özeti.

NextID etkinse liste ve ayrıntı için `nextcontribution.view` gerekir. Yerel kimlik beyanı modu yalnızca yalıtılmış deneme içindir; gerçek kurum kayıtlarını göstermemelidir. Genel katkı kaydı; emeği, ortaya konan işi ve insan faydasını ayrı tutar. Liste, puan veya dağıtım hesabı yapmaz.

## GitHub kaynağı için kabul ölçütleri

1. Main’e birleşmeyen veya izinli HCC kaynağına ait olmayan PR işlenmez.
2. Depo kimliği ve PR numarası tek kayıt oluşturur. Aynı olay tekrar geldiğinde kayıt çoğalmaz.
3. Birleşme kanıtı ve kaynak URL’si ayrıntıda görünür; puansız kayıt “beklemede” görünür, sıfır kabul edilmez.
4. Yerel ekranın yetkisi, özel GitHub emek defterinin kendisine erişim vermez. Aktarımda yalnızca bu ekran için gerekli ve paylaşımı yetkilendirilmiş alanlar kullanılır.
5. Önce puansız örneği doğrula. Resmî GitHub defterine yazma, sayısal puan, insan faydası ve coin dağıtımı ayrı işlemlerdir.
