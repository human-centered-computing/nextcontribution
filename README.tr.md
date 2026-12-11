[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextContribution

[İş akışı ve algoritma](docs/WORKFLOW.tr.md)

## Çalışan yerel modül — 0.2.0-rc.1

NextContribution bağımsız çalışır ve NextLog ile aynı NextLife arayüzünü kullanır.
NextLife/NextID oturumu açıkken otomatik giriş yapılır. İngilizce varsayılan; Türkçe, Almanca ve
Arapça (RTL) seçilebilir. İnsan/AI iş bölümü, emek/çıktı/fayda ayrımı, bağımsız inceleme,
düzeltme ve itiraz geçmişi uygulanmıştır. Kimlik ve işlem yetkileri sunucuda doğrulanır.
NextDeveloper ayrı bir gönderim anahtarı kullanır. Özel veriler zincir dışında kalır; kişi puanı yoktur.

[Mimari](docs/ARCHITECTURE.md) · [Sürüm ve işletim](docs/RELEASE-0.2.0-rc.1.md) ·
[Yol haritası](docs/ROADMAP.md) · [Canlı kabul](docs/MODULE-ACCEPTANCE-2026-12-02.json).
Bu yerel sürüm adayıdır; üretim hazırlığı ve bağımsız kriptografik kanıt doğrulaması tamamlanmadı.

> Bu özel depo Framework tanımından başlatılmıştır. Geliştirme, sürüm ve işletim hazırlığı ayrı inceleme gerektirir. Asıl Framework malzemesi ve geçmişi korunur.
>
> [Kaynak tanım](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextContribution/README.tr.md) · [Planlama ve analiz](https://github.com/human-centered-computing/nextroadmap/tree/main/NextContribution)

> **Yerelleştirme standardı:** İngilizce esas, varsayılan ve yedek dildir; Almanca, Türkçe ve Arapça zorunlu seçilebilir çevirilerdir. Mevcut ek diller korunabilir. Bkz. [HCC politikası](https://github.com/human-centered-computing/.github/blob/main/POLICIES.md#10-multilingual-and-universal-design).

**Her Emek Görünür, Her Katkı Değerli.**

NextContribution, NextLife içinde geliştirilen; projelerdeki insan emeğini kaydetmeyi, doğru kişilere atfetmeyi, doğrulamayı ve uygun yetkiler çerçevesinde görünür kılmayı amaçlayan bir çalışmadır.

## Depo ve modül bağımlılıkları

- **Bağımsız ürün deposu:** [NextContribution](https://github.com/human-centered-computing/nextcontribution)
- [Framework depo kataloğu](https://github.com/human-centered-computing/nextlife-framework/blob/main/README.tr.md)

**İlgili modüller ve depolar (tasarım bağlantılarıdır; çalışan entegrasyon kanıtı değildir):**

- [NextDeveloper](https://github.com/human-centered-computing/nextdeveloper) · [Framework tanımı](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextDeveloper/README.tr.md)
- [NextCode](https://github.com/human-centered-computing/nextcode) · [Framework tanımı](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextCode/README.tr.md)
- [NextAudit](https://github.com/human-centered-computing/nextaudit) · [Framework tanımı](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextAudit/README.tr.md)
- [NextResult](https://github.com/human-centered-computing/nextresult) · [Framework tanımı](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextResult/README.tr.md)
- [NextID](https://github.com/human-centered-computing/nextid) · [Framework tanımı](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextID/README.tr.md)

## Kapsam

Yazılım geliştirme, fikir ve tasarım, araştırma, akademik çalışma, kitap ve içerik yazarlığı, çeviri, editörlük, test ve inceleme gibi farklı katkılar kayıt altına alınabilir. Bir projeye katkı yapan kişi ile dosyayı GitHub/GitLab'a yükleyen kişi aynı olmak zorunda değildir.

## Önerilen mimari (henüz uygulamaya alınmadı)

- **NextContribution:** NextLife içinde başlayacak, ileride bağımsız servis olarak da çalışabilecek katkı ve eser sahipliği kayıt sistemi.
- **Proje kaynakları:** GitHub, kurum içi GitLab ve gerektiğinde başka sistemlerle bağlayıcılar.
- **Ana kayıt deposu:** Önerilen PostgreSQL veritabanı; proje, kişi, katkı, rol, kaynak ve onay kayıtları.
- **İnceleme:** Katkı beyanı, dayanak bağlantıları ve yetkili kişilerce doğrulama; tartışmalı kayıtlar için düzeltme süreci.
- **Blockchain doğrulaması (gelecek aşama):** Uygun onaylanmış kayıtların kriptografik özetlerini ve zaman damgalarını kaydetme. Gizli içerikler veya kişisel veriler doğrudan zincire yazılmaz.

## Temel ilkeler

1. **Emek görünürlüğü:** Anlamlı katkı, yalnızca kod yazmakla sınırlı değildir.
2. **Kanıta dayalı atıf:** Git geçmişi katkı için kanıt sağlayabilir, ancak tek başına fikrî eser sahipliğini kanıtlamaz.
3. **Kurucu ve katkı ayrımı:** İlk fikir ve kurucu rolü ile sonraki çalışmalar ayrı kaydedilir.
4. **Gizlilik:** Özel proje kayıtları otomatik olarak kamuya açılmaz.
5. **İzlenebilir düzeltme:** Yanlış kayıtlarda açıklamalı düzeltme ve denetim izi korunur.
6. **Platform bağımsızlığı:** GitHub ve GitLab veri kaynaklarıdır; katkı sistemi tek bir sağlayıcıya bağımlı tasarlanmaz.

## İlk uygulama sırası

1. NextLife üzerinde katkı veri modelini ve katkı beyanı akışını tasarlamak.
2. GitHub entegrasyonu ve kabul edilmiş katkıları otomatik özetleyen iş akışını geliştirmek.
3. Human-Centered Universe kitabının mevcut bölüm bazlı yazarlık kayıtlarıyla uyum sağlamak.
4. Yerel GitLab entegrasyonunu ve ardından blockchain bütünlük doğrulamasını eklemek.

## Mevcut bağlantılar

NextLife'ın mevcut kurucu ve katkı kayıtları [docs/attribution](https://github.com/human-centered-computing/nextlife-framework/blob/main/docs/attribution/README.md) altında tutulur. Bu klasör onların yerine geçmez; gelecekte otomatik kayıt ve doğrulama altyapısını geliştirmek için ayrılmıştır.

**Durum:** İsteğe bağlı NextLedger bağlantılı çalışan yerel katkı pilotu; güncel uygulama ve test kaydı yukarıdadır.

## NextDeveloper entegrasyonu

Yazılım fabrikası insan ve yapay zekâ destekli katkıların doğrulanabilir kanıtlarını toplar; ayrı bir rakip katkı defteri oluşturmaz. Teknik, tasarım, bilgi paylaşımı, iş birliği, sürdürülebilirlik ve insan faydası kanıtları tutulur; yükleyen kişiyle gerçek katkı sahibi ayrılır. Katkı sahibi değerlendirmeyi görebilir ve itiraz edebilir. Telemetriye dayalı otomatik sıralama veya önemli personel kararı yapılmaz. İlk kaynak adaptörü GitHub, sonraki adaylar yerel altyapılardır.
