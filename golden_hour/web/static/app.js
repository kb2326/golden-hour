"use strict";
const T = {
  en: {offline:"Offline demo: these answers come from fixed rules, not from AI. Everything after them is the real app.",keep:"To come back to this case, keep this page’s link. Anyone with the link can open the case.",gone:"That case was not found. You can start a new one.",
    agT:"Got a reply later? Show it to the agent",agH:"Add a photo of a letter from your bank, insurer or the police. The agent reads it and works out what to do next. In this demo it counts as day {x}.",agUp:"Choose the letter",agRead:"Reading the letter…",agDay:"Day {x}: a reply came",agWork:"The agent is working…",agMore:"Continue",agAsk:"Waiting for your yes",agDone:"The agent has finished for now",
    agYes:"Yes, send this",agMine:"Yes, I will submit it",agNo:"No",agSent:"You approved it. Demo: nothing was really sent.",agYou:"Ready. Only you can submit it.",agOff:"You said no",agLive:"The AI’s choices are live.",agDemo:"Replies from the police portal and the insurer are simulated.",agSave:"Reminder",agStop:"The AI tried a step that our rules do not allow",
    call:"Lost money just now? Call first",title:"I got scammed. Help me act now.",ai:"This helper is AI. It prepares your papers. You check and send them.",
    tell:"1. Tell us what happened",mic:"Tap and speak",stop:"Stop",hearing:"Writing down what you said…",show:"2. Add screenshots",
    showHint:"Payment receipts, chats or a notice you were sent.",upload:"Choose screenshots",claimed:"Have you ever claimed RBI fraud compensation?",
    dontknow:"I don't know",yes:"Yes",no:"No",go:"Prepare my papers",going:"Preparing… about 5 seconds",consent:"Your story and screenshots are sent to an AI service (Sarvam) to be read. Nothing is sent to the police, bank or insurer.",
    foot:"Want to talk to a person? Call 1930, your bank, or HDFC ERGO. This prototype is not a Paytm or HDFC ERGO product. All payments shown are sample data.",
    reading:"Reading…",inHistory:"Found in your Paytm history",shotOnly:"From your screenshot only",notPay:"Saved as evidence",
    act:"Do these in order",check:"What we found",total:"Total lost",isThis:"Is this one of the payments?",add:"Yes, add it",proof:"You mentioned {x}. Add a screenshot so it can be included.",
    cover:"Payment Protect cover",rbi:"RBI compensation scheme",may_apply:"May apply",not_applicable:"Does not apply",unclear:"Not clear",upto:"up to {x}",decides:"{x} decides",
    copy:"Copy text",copied:"Copied",confirm:"I checked this",confirmed:"Checked by you",open:"Open",template:"Standard text",aiText:"AI wrote the “what happened” part from your words. Please check it.",
    cardT:"UPI fraud cover",cardB:"From ₹30 a year, for up to ₹10,000 of UPI fraud. Sold by the insurer, HDFC ERGO.",cardAdd:"Add cover",cardDone:"Demo only. Nothing was bought.",later:"Not now",never:"Don't show again",passed:"Time passed. Still do it.",calm:"What to do now",retry:"Something went wrong. Please try again.",nomic:"The microphone is blocked. You can type instead."},
  hi: {offline:"ऑफ़लाइन डेमो: ये जवाब तय नियमों से हैं, AI से नहीं। इसके बाद का सब असली ऐप है।",keep:"इस केस पर लौटने के लिए इस पेज का लिंक संभालकर रखें। जिसके पास यह लिंक है, वह केस खोल सकता है।",gone:"वह केस नहीं मिला। आप नया शुरू कर सकते हैं।",
    y_check_frozen_money:"हो सकता है पुलिस ने कुछ पैसा समय पर रोक लिया हो।",y_get_claim_status:"बीमा हो, तो कंपनी किसी काग़ज़ का इंतज़ार कर रही हो सकती है।",y_check_deadlines:"जवाब आने से कोई समय सीमा शुरू हो सकती है।",y_attach_letter_to_claim:"बीमा कंपनी को बैंक का लिखित इनकार चाहिए। यही पत्र वह सबूत है।",y_prepare_refund_request:"रुका हुआ पैसा अपने आप वापस नहीं आता। आपको माँगना पड़ता है।",y_prepare_ombudsman_complaint:"बैंक मना करे, तो RBI लोकपाल से मुफ़्त शिकायत कर सकते हैं।",y_set_reminder:"लोकपाल की एक आख़िरी तारीख़ है।",
    agT:"बाद में जवाब आया? एजेंट को दिखाएँ",agH:"बैंक, बीमा कंपनी या पुलिस के पत्र की फ़ोटो जोड़ें। एजेंट पढ़कर अगला कदम तय करता है। इस डेमो में यह दिन {x} माना जाता है।",agUp:"पत्र चुनें",agRead:"पत्र पढ़ा जा रहा है…",agDay:"दिन {x}: जवाब आया",agWork:"एजेंट काम कर रहा है…",agMore:"जारी रखें",agAsk:"आपकी हाँ का इंतज़ार है",agDone:"एजेंट का काम अभी के लिए पूरा",
    agYes:"हाँ, भेजें",agMine:"हाँ, मैं जमा करूँगा/करूँगी",agNo:"नहीं",agSent:"आपने मंज़ूरी दी। डेमो: असल में कुछ नहीं भेजा गया।",agYou:"तैयार है। इसे सिर्फ़ आप जमा कर सकते हैं।",agOff:"आपने मना किया",agLive:"AI के फ़ैसले असली हैं।",agDemo:"पुलिस पोर्टल और बीमा कंपनी के जवाब नक़ली (डेमो) हैं।",agSave:"याद दिलाएँगे",agStop:"AI का एक कदम नियमों ने रोक दिया",s_upi_app:"UPI ऐप में शिकायत करें",
    g_check_frozen_money:"रुका हुआ पैसा देखा",g_get_claim_status:"बीमा क्लेम देखा",g_check_deadlines:"समय सीमा देखी",g_attach_letter_to_claim:"पत्र को क्लेम के लिए तैयार किया",g_prepare_refund_request:"पैसे वापसी का अनुरोध तैयार किया",g_prepare_ombudsman_complaint:"RBI लोकपाल की शिकायत तैयार की",g_set_reminder:"तारीख़ याद रखी",
    p_attach_to_claim:"बैंक का इनकार बीमा कंपनी को भेजें",p_refund_request:"रुका हुआ पैसा वापस माँगें",p_ombudsman_complaint:"RBI लोकपाल से शिकायत",o_refused:"मना किया",o_accepted:"मान लिया",o_needs_document:"और काग़ज़ माँगे",o_money_held:"पैसा रोका गया है",o_unclear:"साफ़ नहीं",w_bank:"बैंक",w_insurer:"बीमा कंपनी",w_police:"पुलिस",w_other:"अन्य",
    call:"अभी पैसे गए? पहले फ़ोन करें",title:"मेरे साथ ठगी हुई है। अभी मदद चाहिए।",ai:"यह सहायक AI है। यह आपके काग़ज़ तैयार करता है। जाँचना और भेजना आपका काम है।",
    tell:"1. बताइए क्या हुआ",mic:"दबाकर बोलें",stop:"रोकें",hearing:"आपकी बात लिखी जा रही है…",show:"2. स्क्रीनशॉट जोड़ें",
    showHint:"पेमेंट की रसीद, चैट या भेजा गया नोटिस।",upload:"स्क्रीनशॉट चुनें",claimed:"क्या आपने पहले कभी RBI धोखाधड़ी मुआवज़ा लिया है?",
    dontknow:"पता नहीं",yes:"हाँ",no:"नहीं",go:"मेरे काग़ज़ तैयार करें",going:"तैयार हो रहा है… लगभग 5 सेकंड",consent:"आपकी बात और स्क्रीनशॉट पढ़ने के लिए AI सेवा (Sarvam) को भेजे जाते हैं। पुलिस, बैंक या बीमा कंपनी को कुछ नहीं भेजा जाता।",
    act:"इसी क्रम में करें",check:"हमें क्या मिला",total:"कुल नुकसान",isThis:"क्या यह भुगतान उन्हीं में से है?",add:"हाँ, जोड़ें",copy:"कॉपी करें",copied:"कॉपी हो गया",confirm:"मैंने जाँच लिया",confirmed:"आपने जाँच लिया",calm:"अब क्या करें",
    reading:"पढ़ा जा रहा है…",inHistory:"आपकी Paytm हिस्ट्री में मिला",shotOnly:"सिर्फ़ आपके स्क्रीनशॉट से",notPay:"सबूत के तौर पर रखा गया",proof:"आपने {x} बताया। इसे जोड़ने के लिए स्क्रीनशॉट दें।",
    cover:"Payment Protect बीमा",rbi:"RBI मुआवज़ा योजना",may_apply:"लागू हो सकता है",not_applicable:"लागू नहीं",unclear:"साफ़ नहीं",upto:"{x} तक",decides:"फ़ैसला: {x}",open:"बाकी",template:"मानक लेख",
    aiText:"“क्या हुआ” वाला हिस्सा AI ने आपकी बात से अंग्रेज़ी में लिखा है। कृपया जाँच लें।",passed:"समय निकल गया। फिर भी करें।",guidance:"पहला घंटा: पैसा रुकने की सबसे अच्छी उम्मीद (1930)",deadline:"बीमा कंपनी को बताने का समय",
    s_1930:"अभी 1930 पर फ़ोन करें",s_ncrp:"cybercrime.gov.in पर शिकायत",s_bank:"बैंक में विवाद दर्ज करें",s_insurer:"Payment Protect क्लेम",s_rbi_form:"RBI मुआवज़ा फ़ॉर्म (बाद में)",rbi_deadline:"1930 या पोर्टल और अपने बैंक को बताएँ (RBI योजना)",
    cardT:"UPI धोखाधड़ी बीमा",cardB:"₹30 सालाना से, ₹10,000 तक की UPI धोखाधड़ी के लिए। बीमा कंपनी: HDFC ERGO।",cardAdd:"बीमा जोड़ें",cardDone:"यह सिर्फ़ डेमो है। कुछ ख़रीदा नहीं गया।",later:"अभी नहीं",never:"फिर न दिखाएँ",
    k_digital_arrest:"नक़ली पुलिस / डिजिटल अरेस्ट",k_fake_customer_care:"नक़ली कस्टमर केयर",k_investment_task:"निवेश या टास्क ठगी",k_kyc_bill_cutoff:"नक़ली KYC या बिल कटने की धमकी",k_receive_money_qr:"“पैसे पाने” वाला QR",k_loan_app:"लोन ऐप ठगी",k_other:"ऑनलाइन पेमेंट ठगी",
    a_scam_loss:["पैसे वापस दिलाने का दावा करने वाले को पैसे न दें। वह दूसरी ठगी है।","UPI PIN बदलें और स्क्रीन शेयर करने वाला ऐप हटा दें।","बैंक मना करे या समय पर जवाब न दे, तो cms.rbi.org.in पर RBI लोकपाल से मुफ़्त शिकायत करें।"],
    a_near_miss:["आपके पैसे नहीं गए हैं। फ़ोन काट दें और जवाब न दें।","कोई ऐप न डालें, QR स्कैन न करें, OTP या PIN न बताएँ।","नंबर की शिकायत 1930 या चक्षु (sancharsaathi.gov.in) पर करें।"]},
  ta: {offline:"ஆஃப்லைன் டெமோ: இந்தப் பதில்கள் நிலையான விதிகளிலிருந்து வருகின்றன, AI-இலிருந்து அல்ல. அதன் பிறகு உள்ள அனைத்தும் உண்மையான ஆப்.",keep:"இந்த வழக்குக்குத் திரும்ப வர, இந்தப் பக்கத்தின் இணைப்பை வைத்துக்கொள்ளுங்கள். இணைப்பு உள்ள எவரும் வழக்கைத் திறக்கலாம்.",gone:"அந்த வழக்கு கிடைக்கவில்லை. புதிதாகத் தொடங்கலாம்.",
    y_check_frozen_money:"காவல்துறை கொஞ்சம் பணத்தை நேரத்தில் முடக்கியிருக்கலாம்.",y_get_claim_status:"காப்பீடு இருந்தால், நிறுவனம் ஏதாவது ஆவணத்துக்காகக் காத்திருக்கலாம்.",y_check_deadlines:"பதில் வந்ததும் ஒரு கால வரம்பு தொடங்கலாம்.",y_attach_letter_to_claim:"வங்கி மறுத்ததற்கான எழுத்துப்பூர்வ ஆதாரம் காப்பீட்டு நிறுவனத்துக்குத் தேவை. இந்தக் கடிதமே அந்த ஆதாரம்.",y_prepare_refund_request:"முடக்கப்பட்ட பணம் தானாகத் திரும்பி வராது. நீங்கள்தான் கேட்க வேண்டும்.",y_prepare_ombudsman_complaint:"வங்கி மறுத்தால், RBI குறைதீர்ப்பாளரிடம் இலவசமாகப் புகார் செய்யலாம்.",y_set_reminder:"குறைதீர்ப்பாளரிடம் செல்ல ஒரு கடைசி நாள் உண்டு.",
    agT:"பிறகு பதில் வந்ததா? ஏஜென்டிடம் காட்டுங்கள்",agH:"வங்கி, காப்பீட்டு நிறுவனம் அல்லது காவல்துறை அனுப்பிய கடிதத்தின் படத்தைச் சேர்க்கவும். ஏஜென்ட் படித்து, அடுத்து என்ன செய்வது என்று முடிவு செய்யும். இந்த டெமோவில் இது {x}-ஆம் நாள்.",agUp:"கடிதத்தைத் தேர்ந்தெடுக்கவும்",agRead:"கடிதத்தைப் படிக்கிறோம்…",agDay:"நாள் {x}: பதில் வந்தது",agWork:"ஏஜென்ட் வேலை செய்கிறது…",agMore:"தொடரவும்",agAsk:"உங்கள் சம்மதத்திற்காகக் காத்திருக்கிறது",agDone:"ஏஜென்ட் இப்போதைக்கு முடித்தது",
    agYes:"ஆம், அனுப்பு",agMine:"ஆம், நானே சமர்ப்பிக்கிறேன்",agNo:"வேண்டாம்",agSent:"நீங்கள் சம்மதித்தீர்கள். டெமோ: உண்மையில் எதுவும் அனுப்பப்படவில்லை.",agYou:"தயார். இதை நீங்கள் மட்டுமே சமர்ப்பிக்க முடியும்.",agOff:"வேண்டாம் என்றீர்கள்",agLive:"AI எடுக்கும் முடிவுகள் உண்மையானவை.",agDemo:"காவல்துறை போர்ட்டல், காப்பீட்டு நிறுவனத்தின் பதில்கள் டெமோவுக்கானவை.",agSave:"நினைவூட்டல்",agStop:"AI எடுத்த ஒரு படியை எங்கள் விதிகள் தடுத்தன",s_upi_app:"UPI செயலியில் புகார்",
    g_check_frozen_money:"முடக்கப்பட்ட பணத்தைப் பார்த்தது",g_get_claim_status:"காப்பீட்டு கிளைமைப் பார்த்தது",g_check_deadlines:"கடைசி நாட்களைப் பார்த்தது",g_attach_letter_to_claim:"கடிதத்தைக் கிளைமுக்குத் தயார் செய்தது",g_prepare_refund_request:"பணத்தைத் திரும்பக் கேட்கும் மனுவைத் தயார் செய்தது",g_prepare_ombudsman_complaint:"RBI குறைதீர்ப்பாளர் புகாரைத் தயார் செய்தது",g_set_reminder:"கடைசி நாளைக் குறித்து வைத்தது",
    p_attach_to_claim:"வங்கியின் மறுப்பைக் காப்பீட்டு நிறுவனத்துக்கு அனுப்புங்கள்",p_refund_request:"முடக்கப்பட்ட பணத்தைத் திரும்பக் கேளுங்கள்",p_ombudsman_complaint:"RBI குறைதீர்ப்பாளரிடம் புகார்",o_refused:"மறுத்தது",o_accepted:"ஏற்றது",o_needs_document:"மேலும் ஆவணம் கேட்டது",o_money_held:"பணம் முடக்கப்பட்டுள்ளது",o_unclear:"தெளிவில்லை",w_bank:"வங்கி",w_insurer:"காப்பீட்டு நிறுவனம்",w_police:"காவல்துறை",w_other:"மற்றவை",
    call:"இப்போதுதான் பணம் போனதா? முதலில் அழையுங்கள்",title:"நான் ஏமாற்றப்பட்டேன். இப்போதே உதவுங்கள்.",ai:"இந்த உதவியாளர் AI. இது உங்கள் ஆவணங்களைத் தயார் செய்யும். சரிபார்த்து அனுப்புவது நீங்கள்தான்.",
    tell:"1. என்ன நடந்தது என்று சொல்லுங்கள்",mic:"அழுத்திப் பேசுங்கள்",stop:"நிறுத்து",hearing:"நீங்கள் சொன்னதை எழுதுகிறோம்…",show:"2. ஸ்கிரீன்ஷாட் சேர்க்கவும்",
    showHint:"பணம் செலுத்திய ரசீது, சாட் அல்லது வந்த நோட்டீஸ்.",upload:"ஸ்கிரீன்ஷாட்டைத் தேர்ந்தெடுக்கவும்",claimed:"இதற்கு முன் RBI மோசடி இழப்பீடு பெற்றிருக்கிறீர்களா?",
    dontknow:"தெரியாது",yes:"ஆம்",no:"இல்லை",go:"என் ஆவணங்களைத் தயார் செய்",going:"தயாராகிறது… சுமார் 5 வினாடி",consent:"உங்கள் கதையும் ஸ்கிரீன்ஷாட்களும் படிப்பதற்காக AI சேவைக்கு (Sarvam) அனுப்பப்படும். காவல்துறை, வங்கி, காப்பீட்டு நிறுவனத்துக்கு எதுவும் அனுப்பப்படாது.",
    act:"இந்த வரிசையில் செய்யுங்கள்",check:"நாங்கள் கண்டது",total:"மொத்த இழப்பு",isThis:"இதுவும் அந்தப் பணமா?",add:"ஆம், சேர்",copy:"நகலெடு",copied:"நகலெடுத்தாயிற்று",confirm:"சரிபார்த்தேன்",confirmed:"நீங்கள் சரிபார்த்தீர்கள்",calm:"இப்போது என்ன செய்வது",
    reading:"படிக்கிறோம்…",inHistory:"உங்கள் Paytm வரலாற்றில் உள்ளது",shotOnly:"உங்கள் ஸ்கிரீன்ஷாட்டில் மட்டும்",notPay:"ஆதாரமாகச் சேமிக்கப்பட்டது",proof:"{x} என்று சொன்னீர்கள். அதைச் சேர்க்க ஸ்கிரீன்ஷாட் கொடுங்கள்.",
    cover:"Payment Protect காப்பீடு",rbi:"RBI இழப்பீட்டுத் திட்டம்",may_apply:"பொருந்தலாம்",not_applicable:"பொருந்தாது",unclear:"தெளிவில்லை",upto:"{x} வரை",decides:"முடிவு செய்வது: {x}",open:"மீதம்",template:"நிலையான வாசகம்",
    aiText:"“என்ன நடந்தது” பகுதியை நீங்கள் சொன்னதிலிருந்து AI ஆங்கிலத்தில் எழுதியது. சரிபார்க்கவும்.",passed:"நேரம் கடந்துவிட்டது. இருந்தாலும் செய்யுங்கள்.",guidance:"முதல் ஒரு மணி நேரம்: பணத்தை முடக்க நல்ல வாய்ப்பு (1930)",deadline:"காப்பீட்டு நிறுவனத்திடம் சொல்ல மீதமுள்ள நேரம்",
    s_1930:"இப்போதே 1930-ஐ அழையுங்கள்",s_ncrp:"cybercrime.gov.in-இல் புகார்",s_bank:"வங்கியில் முறையீடு",s_insurer:"Payment Protect கிளைம்",s_rbi_form:"RBI இழப்பீட்டுப் படிவம் (பிறகு)",rbi_deadline:"1930 அல்லது போர்ட்டலிலும் உங்கள் வங்கியிலும் தெரிவியுங்கள் (RBI திட்டம்)",
    cardT:"UPI மோசடி காப்பீடு",cardB:"ஆண்டுக்கு ₹30 முதல், ₹10,000 வரையிலான UPI மோசடிக்கு. காப்பீட்டு நிறுவனம்: HDFC ERGO.",cardAdd:"காப்பீட்டைச் சேர்",cardDone:"இது டெமோ மட்டுமே. எதுவும் வாங்கப்படவில்லை.",later:"இப்போது வேண்டாம்",never:"மீண்டும் காட்டாதே",
    k_digital_arrest:"போலி போலீஸ் / டிஜிட்டல் அரெஸ்ட்",k_fake_customer_care:"போலி கஸ்டமர் கேர்",k_investment_task:"முதலீடு அல்லது டாஸ்க் மோசடி",k_kyc_bill_cutoff:"போலி KYC அல்லது மின்துண்டிப்பு மிரட்டல்",k_receive_money_qr:"“பணம் பெற” QR மோசடி",k_loan_app:"கடன் செயலி மோசடி",k_other:"ஆன்லைன் பணமோசடி",
    a_scam_loss:["பணத்தை மீட்டுத் தருவதாகச் சொல்பவருக்குப் பணம் கொடுக்காதீர்கள். அது இரண்டாவது மோசடி.","UPI PIN-ஐ மாற்றுங்கள். திரையைப் பகிரும் செயலியை நீக்குங்கள்.","வங்கி மறுத்தாலோ நேரத்தில் பதிலளிக்காவிட்டாலோ, cms.rbi.org.in-இல் RBI குறைதீர்ப்பாளரிடம் இலவசமாகப் புகார் செய்யுங்கள்."],
    a_near_miss:["உங்கள் பணம் போகவில்லை. அழைப்பைத் துண்டியுங்கள், பதில் அளிக்காதீர்கள்.","எந்தச் செயலியும் நிறுவ வேண்டாம், QR ஸ்கேன் செய்ய வேண்டாம், OTP அல்லது PIN சொல்ல வேண்டாம்.","அந்த எண்ணை 1930 அல்லது சக்ஷு (sancharsaathi.gov.in) இல் புகார் செய்யுங்கள்."]},
};
const $ = (id) => document.getElementById(id);
let lang = localStorage.getItem("lang") || "ta", offline = false, caseId = null, pending = 0, ticker = null, last = null;
const t = (k, x) => ((T[lang][k] ?? T.en[k]) || k).replace("{x}", x ?? "");
const local = (k, fallback) => T[lang][k] ?? fallback;  // server text is English; use a local version if there is one

function el(tag, props = {}, ...kids) {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...kids.filter((k) => k != null));
  return n;
}
const inr = (p) => "₹" + (p / 100).toLocaleString("en-IN", {maximumFractionDigits: 2});
const when = (s) => s ? new Date(s).toLocaleString("en-IN", {day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata"}) : "";

function setLang(l) {
  lang = l; localStorage.setItem("lang", l); document.documentElement.lang = l;
  document.querySelectorAll("[data-t]").forEach((n) => { n.textContent = t(n.dataset.t); });
  document.querySelectorAll("[data-lang]").forEach((b) => { b.classList.toggle("on", b.dataset.lang === l); b.setAttribute("aria-pressed", b.dataset.lang === l); });
  if (last) render(last);
}
function fail(msg) { $("error").textContent = msg || ""; $("error").hidden = !msg; }

async function api(path, opts) {
  let r;
  try { r = await fetch("/api/cases" + path, {method: "POST", ...opts}); } catch { throw new Error(t("retry")); }
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof body.detail === "string" ? body.detail : t("retry"));
  return body;
}
/* one shared request, so two uploads at once cannot open two cases */
let opening = null;
function ensureCase() {
  opening ??= api("").then((c) => { history.replaceState(null, "", "#case=" + c.id); return (caseId = c.id); }).catch((e) => { opening = null; throw e; });
  return opening;
}
const form = (blob, name) => { const f = new FormData(); f.append("file", blob, name); return {body: f}; };

/* voice: clips stop at 28 s because the speech service takes 30 s at most */
let rec = null, limit = null;
$("mic").onclick = async () => {
  if (rec) return rec.stop();
  fail();
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({audio: true}); } catch { return fail(t("nomic")); }
  const parts = [];
  rec = new MediaRecorder(stream);
  const label = $("mic").querySelector("span"), started = Date.now();
  const count = setInterval(() => { label.textContent = `${t("stop")} (${Math.max(0, 28 - Math.floor((Date.now() - started) / 1000))})`; }, 250);
  rec.ondataavailable = (e) => parts.push(e.data);
  rec.onstop = async () => {
    clearInterval(count); clearTimeout(limit); stream.getTracks().forEach((s) => s.stop());
    const type = rec.mimeType || "audio/webm"; rec = null;
    $("mic").setAttribute("aria-pressed", "false"); $("mic").disabled = true; label.textContent = t("hearing");
    try {
      const id = await ensureCase();
      const {text} = await api(`/${id}/audio`, form(new Blob(parts, {type}), type.includes("mp4") ? "clip.m4a" : "clip.webm"));
      $("story").value = ($("story").value.trim() + " " + text).trim();
    } catch (e) { fail(e.message); }
    $("mic").disabled = false; label.textContent = t("mic");
  };
  rec.start(); limit = setTimeout(() => rec && rec.stop(), 28000);
  $("mic").setAttribute("aria-pressed", "true");
};

/* screenshots are read while the user keeps talking */
$("files").onchange = async (ev) => {
  const files = [...ev.target.files]; ev.target.value = ""; fail();
  await Promise.all(files.map(async (file) => {
    const li = el("li", {}, el("span", {className: "meta", textContent: `${file.name}: ${t("reading")}`}));
    $("evidence").append(li); busy(1);
    try {
      const id = await ensureCase();
      const {evidence: e, in_history} = await api(`/${id}/screenshots`, form(file, file.name));
      const paid = e.amount_paise && ["upi_receipt", "bank_sms"].includes(e.doc_type);
      li.replaceChildren(
        el("div", {className: "amt", textContent: paid ? inr(e.amount_paise) : file.name}),
        el("div", {className: "meta", textContent: [e.payee_name, e.utr && "UTR " + e.utr, when(e.paid_at)].filter(Boolean).join(" · ")}),
        el("span", {className: "chip" + (in_history ? " ok" : ""), textContent: t(in_history ? "inHistory" : paid ? "shotOnly" : "notPay")}));
    } catch (e) { li.remove(); fail(e.message); }
    busy(-1);
  }));
};
function busy(d) { pending += d; $("go").disabled = pending > 0; }

$("go").onclick = async () => {
  fail(); busy(1); $("go").textContent = t("going");
  try {
    const id = await ensureCase(), c = $("claimed").value;
    show(await api(`/${id}/analyse`, {headers: {"Content-Type": "application/json"}, body: JSON.stringify({story: $("story").value.trim(), claimed_rbi_before: c === "" ? null : c === "true", sample_has_cover: $("cover").value === "true", sample_frozen: $("frozen").value === "true"})}));
    $("result").scrollIntoView({behavior: "smooth", block: "start"});
  } catch (e) { fail(e.message); }
  busy(-1); $("go").textContent = t("go");
};
async function act(path) { try { show(await api(`/${caseId}${path}`)); } catch (e) { fail(e.message); } }
function show(c) { last = c; document.querySelector("main").classList.add("two"); $("result").hidden = false; render(c); }

const SCAMS = {digital_arrest: "Fake police / digital arrest", fake_customer_care: "Fake customer care", investment_task: "Investment or task scam",
  kyc_bill_cutoff: "Fake KYC or bill cut-off", receive_money_qr: "“Receive money” QR scam", loan_app: "Loan app fraud", other: "Online payment fraud"};
const KINDS = {failed_payment: "Failed payment, not a scam", non_delivery: "Order not delivered, not a payment scam", wrong_upi_id: "Sent to the wrong person, not a scam"};

function left(due) {
  const m = Math.floor((new Date(due) - Date.now()) / 60000);
  return m <= 0 ? t("passed") : m < 120 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
}
function verdict(name, v) {
  const limit = v.limit_paise && v.status === "may_apply" ? ", " + t("upto", inr(v.limit_paise)) : "";
  return el("div", {className: "verdict"}, el("b", {textContent: `${name}: ${t(v.status)}${limit}`}),
    el("span", {className: "meta", textContent: v.reason + " "}), el("span", {className: "who", textContent: t("decides", v.decided_by[0].toUpperCase() + v.decided_by.slice(1))}));
}
function payRow(p, button) {
  return el("div", {className: "row"}, el("div", {}, el("div", {className: "amt", textContent: inr(p.amount_paise)}),
    el("div", {className: "meta", textContent: [p.payee_name, p.utr && "UTR " + p.utr, when(p.paid_at)].filter(Boolean).join(" · ")}),
    button ? null : el("span", {className: "chip" + (p.sources.includes("passbook") ? " ok" : ""), textContent: t(p.sources.includes("passbook") ? "inHistory" : "shotOnly")})), button || null);
}
function draftCard(d, i, open) {
  const done = d.status === "confirmed";
  const copy = el("button", {className: "second", textContent: t("copy")});
  copy.onclick = async () => { await navigator.clipboard.writeText(d.body); copy.textContent = t("copied"); };
  const ok = el("button", {className: "primary", textContent: t(done ? "confirmed" : "confirm"), disabled: done, onclick: () => act(`/drafts/${d.channel}/confirm`)});
  return el("details", {className: "card draft", open},
    el("summary", {}, el("span", {textContent: `${i + 1}. ${local("s_" + d.channel, d.title)}`}), el("span", {className: "chip" + (done ? " ok" : ""), textContent: done ? t("confirmed") : t("open")})),
    el("pre", {textContent: d.body}),
    ["ncrp", "bank", "insurer"].includes(d.channel) ? el("p", {className: "note", textContent: t(d.used_template ? "template" : "aiText")}) : null,
    el("ul", {}, ...d.checklist.map((x) => el("li", {textContent: x}))), el("div", {className: "btns"}, copy, ok));
}

const STEP = {check_frozen_money: "Checked for frozen money", get_claim_status: "Checked the insurance claim", check_deadlines: "Checked the deadlines", attach_letter_to_claim: "Prepared the letter for the claim",
  prepare_refund_request: "Prepared the refund request", prepare_ombudsman_complaint: "Prepared an RBI Ombudsman complaint", set_reminder: "Saved the last day"};
const WHY = {check_frozen_money: "The police may have stopped some of the money in time.", get_claim_status: "If you have cover, the insurer may be waiting for a document.", check_deadlines: "A reply can start a time limit.",
  attach_letter_to_claim: "The insurer needs the bank's refusal in writing. This letter is that proof.", prepare_refund_request: "Frozen money does not come back by itself. You have to ask for it.",
  prepare_ombudsman_complaint: "When a bank refuses, you can complain to the RBI Ombudsman for free.", set_reminder: "The Ombudsman has a last date."};
const WHO = {bank: "Bank", insurer: "Insurer", police: "Police", other: "Other"};
const SAID = {refused: "refused", accepted: "agreed", needs_document: "asked for a document", money_held: "money is on hold", unclear: "not clear"};
const DAY = 20, ORDER = ["refund_request", "attach_to_claim", "ombudsman_complaint"];  // everyone's money first, then the claim

/* one request runs the agent until it needs the user; meanwhile we read the case, so each step shows as it happens.
   The run lives on the server, so a lost connection loses nothing: "Continue" carries on from the last saved step. */
let running = false;
async function runAgent() {
  if (running) return;
  running = true; fail(); render(last);
  const look = setInterval(async () => {
    try { const c = await api(`/${caseId}`, {method: "GET"}); if (running && c.follow) show(c); } catch { /* the main request reports errors */ }
  }, 400);
  try { show(await api(`/${caseId}/agent/run`)); } catch (e) { fail(e.message); }
  clearInterval(look); running = false; render(last);
}
function letterCard() {
  const name = el("span", {textContent: t("agUp")}), input = el("input", {type: "file", accept: "image/png,image/jpeg"});
  input.onchange = async () => {
    if (!input.files[0]) return;
    fail(); input.disabled = true; name.textContent = t("agRead");
    try {
      show(await api(`/${caseId}/letter?day=${DAY}`, form(input.files[0], input.files[0].name)));
      $("result").scrollIntoView({behavior: "smooth", block: "start"});
      runAgent();
    } catch (e) { fail(e.message); input.disabled = false; input.value = ""; name.textContent = t("agUp"); }
  };
  return el("div", {className: "card", id: "letter"}, el("h2", {textContent: t("agT")}), el("p", {className: "hint", textContent: t("agH", DAY)}), el("label", {className: "upload"}, input, name));
}
function paperCard(p) {
  const waiting = p.status === "waiting", app = p.sent_by === "app";
  const say = (yes) => () => act(`/agent/${p.kind}/${yes}`);
  return el("details", {className: "card draft", open: waiting},
    el("summary", {}, el("span", {textContent: local("p_" + p.kind, p.title)}), el("span", {className: "chip" + (p.status === "approved" ? " ok" : ""), textContent: t(waiting ? "agAsk" : p.status === "approved" ? "confirmed" : "agOff")})),
    el("pre", {textContent: p.body}), el("ul", {}, ...p.checklist.map((x) => el("li", {textContent: x}))),
    waiting ? el("div", {className: "btns"}, el("button", {className: "second", textContent: t("agNo"), onclick: say("no")}), el("button", {className: "primary", textContent: t(app ? "agYes" : "agMine"), onclick: say("yes")}))
      : p.status === "approved" ? el("p", {className: "note", textContent: t(app ? "agSent" : "agYou")}) : null);
}
function agentCards(f) {
  const l = f.letters.at(-1), working = f.state === "working";
  const status = working ? (running ? el("p", {className: "working", textContent: t("agWork")}) : el("button", {className: "primary", textContent: t("agMore"), onclick: runAgent}))
    : el("p", {}, el("b", {textContent: t(f.state === "waiting" ? "agAsk" : "agDone")}));
  return [el("div", {className: "card agent"}, el("h2", {textContent: t("agDay", f.day)}),
    el("p", {}, el("b", {textContent: `${local("w_" + l.sender, WHO[l.sender])}: ${local("o_" + l.outcome, SAID[l.outcome])}`}), l.quote ? el("span", {className: "meta", textContent: ` “${l.quote}”`}) : null),
    el("ol", {className: "steps"}, ...f.steps.filter((s) => s.shown).map((s) => el("li", {className: s.ok ? "" : "no"}, el("b", {textContent: s.ok ? local("g_" + s.tool, STEP[s.tool]) : t("agStop")}),
      el("span", {textContent: s.shown}), s.ok ? el("span", {className: "meta", textContent: local("y_" + s.tool, WHY[s.tool])}) : null))),
    status, f.note ? el("p", {className: "note", textContent: f.note}) : null, ...f.reminders.map((r) => el("p", {className: "note", textContent: `${t("agSave")}: ${r.title}, ${new Date(r.due_at).toLocaleDateString("en-IN", {day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata"})}`})),
    el("p", {className: "hint", textContent: (offline ? "" : t("agLive") + " ") + t("agDemo")})),
    ...(working ? [] : [...f.proposals].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind)).map(paperCard))];
}
function render(c) {
  const out = c.follow ? agentCards(c.follow) : [], f = c.facts;
  if (c.timers.length && !c.follow) out.push(el("div", {className: "timers"}, ...c.timers.map((x) => {
    const b = el("b", {textContent: left(x.due_at)}); b.dataset.due = x.due_at;
    return el("div", {className: "timer"}, b, el("span", {textContent: local(x.kind, x.label)}));
  })));
  const found = el("div", {className: "card"}, el("h2", {textContent: t("check")}),
    el("p", {}, el("b", {textContent: KINDS[f.kind] || local("k_" + f.scam_type, SCAMS[f.scam_type])})), f.cues.length ? el("p", {className: "meta", textContent: f.cues.map((q) => `“${q}”`).join("  ")}) : null,
    ...c.payments.map((p) => payRow(p)), c.payments.length ? el("div", {className: "sum"}, el("span", {textContent: t("total")}), el("span", {className: "amt", textContent: inr(c.total_paise)})) : null);
  out.push(found);
  if (c.candidates.length) out.push(el("div", {className: "card"}, el("h2", {textContent: t("isThis")}),
    ...c.candidates.map((p) => payRow(p, el("button", {className: "second", textContent: t("add"), onclick: () => act(`/payments/${p.id}/accept`)})))));
  for (const a of c.unproven_amounts_paise) out.push(el("p", {className: "note", textContent: t("proof", inr(a))}));
  for (const n of c.notices) out.push(el("p", {className: "note", textContent: n}));
  if (c.cover && c.payments.length) out.push(el("div", {className: "card"}, verdict(t("cover"), c.cover), verdict(t("rbi"), c.rbi)));
  if (c.drafts.length) {
    const next = c.drafts.findIndex((d) => d.status !== "confirmed");
    out.push(el("h2", {textContent: t("act")}), ...c.drafts.map((d, i) => draftCard(d, i, i === next && !c.follow)));
    if (c.follow?.state !== "working") out.push(letterCard());
  }
  out.push(el("div", {className: "card"}, el("h2", {textContent: t("calm")}), el("ul", {className: "advice"}, ...local("a_" + f.kind, c.advice).map((a) => el("li", {textContent: a})))));
  if (c.show_cover_card && !localStorage.getItem("noCoverCard")) {
    const card = el("div", {className: "card"}, el("h2", {textContent: t("cardT")}), el("p", {textContent: t("cardB")}));
    const hide = (forever) => () => { if (forever) localStorage.setItem("noCoverCard", "1"); card.remove(); };
    card.append(el("button", {className: "primary", textContent: t("cardAdd"), onclick: () => card.replaceChildren(el("p", {className: "note", textContent: t("cardDone")}))}), el("div", {className: "btns"}, el("button", {className: "second", textContent: t("later"), onclick: hide(false)}), el("button", {className: "second", textContent: t("never"), onclick: hide(true)})));
    out.push(card);
  }
  out.push(el("p", {className: "hint", textContent: t("keep")}));
  $("result").replaceChildren(...out);
  clearInterval(ticker);
  ticker = setInterval(() => document.querySelectorAll("[data-due]").forEach((b) => { b.textContent = left(b.dataset.due); }), 15000);
}
document.querySelectorAll("[data-lang]").forEach((b) => { b.onclick = () => setLang(b.dataset.lang); });

/* the case link: #case=<id> opens the same case again. Demo only: anyone with the link can open it, until there is a login */
const linked = location.hash.match(/^#case=([0-9a-f]{32})$/);
if (linked) {
  caseId = linked[1]; opening = Promise.resolve(caseId);
  fetch("/api/cases/" + caseId).then((r) => (r.ok ? r.json() : Promise.reject())).then((c) => { $("story").value = c.story; if (c.facts) show(c); })
    .catch(() => { caseId = opening = null; history.replaceState(null, "", location.pathname); fail(t("gone")); });
}
/* offline demo: say so on every screen */
fetch("/api/about").then((r) => r.json()).then((a) => {
  if (!a.offline) return;
  offline = true;
  const b = el("p", {className: "offline", role: "status"}); b.dataset.t = "offline";
  document.querySelector("main").before(b); setLang(lang);
}).catch(() => {});
setLang(lang);
