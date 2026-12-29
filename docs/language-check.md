# Please check ADA's languages

**No native speaker has checked these lines yet.** Sarvam Mayura translated them, and Claude, the AI that helped to build ADA, then rewrote most of them, because some meant something else. It wrote the lines of the Guard itself. Both can be wrong.

If you speak one of these languages, read its table and look for:
1. a wrong meaning,
2. words that sound stiff, rude or odd to a student,
3. words that should stay English, or English words that shouldn't be there.

Words in braces are blanks. `{task}` becomes the name of a task, so please keep them as they are. To correct a line, change it in `backend/languages/<code>.json` under the name in the last column, or open an issue on GitHub with that name and your line.

Languages: [हिन्दी (Hindi)](#hindi), [বাংলা (Bengali)](#bengali), [தமிழ் (Tamil)](#tamil), [తెలుగు (Telugu)](#telugu), [ಕನ್ನಡ (Kannada)](#kannada), [മലയാളം (Malayalam)](#malayalam), [मराठी (Marathi)](#marathi), [ગુજરાતી (Gujarati)](#gujarati), [ਪੰਜਾਬੀ (Punjabi)](#punjabi), [ଓଡ଼ିଆ (Odia)](#odia)

## Hindi

हिन्दी, in `hi.json`. ADA's voice is `roopa_hi_companion`.

| हिन्दी | English | Name |
|---|---|---|
| मैं {robot} हूँ। {task} आपका wait कर रहा है। | {robot} here. {task} is waiting. | `say.lock_task` |
| मैं {robot} हूँ। Feed अभी lock है। | {robot} here. The feed is locked. | `say.lock` |
| {task} का time हो गया। | it's time for {task}. | `say.reminder` |
| Continue करें? | Continue? | `say.continue` |
| मैंने {task} को छोटा कर दिया। | I made {task} shorter. | `say.shortened` |
| मैंने {task} drop कर दिया। | I dropped {task}. | `say.dropped` |
| आपने {task} {position} पर pause किया था। | You paused {task} at {position}. | `paused.task_at` |
| आपने {task} pause किया था। | You paused {task}. | `paused.task` |
| आपने अपना study video {position} पर pause किया था। | You paused your study video at {position}. | `paused.video_at` |
| आपने अपना study video pause किया था। | You paused your study video. | `paused.video` |
| Feed lock हो गई | Feed locked | `lock.title` |
| Shorts और Reels {time} पर फिर खुलेंगे। | Shorts and Reels open again at {time}. | `lock.until` |
| मेरे task पर वापस | Back to my task | `lock.back` |
| इस tab को close कर दीजिए | Close this tab | `lock.close` |
| अगला: {task} | Next: {task} | `next` |
| कोई task set नहीं है। ADA के dashboard से एक add कर लीजिए। | No task set. Add one from ADA's dashboard. | `no_task` |
| मैं ADA हूँ | ADA here | `entry.title` |
| आपके पास {count} scroll बाकी है। | You have {count} scroll left. | `entry.left_one` |
| आपके पास {count} scrolls बाकी हैं। | You have {count} scrolls left. | `entry.left_many` |
| Task start कीजिए | Start task | `start_task` |
| मुझे यह video चाहिए | I need this video | `need_video` |
| यह एक distraction लग रहा है | This looks like a distraction | `distraction.title` |
| यह study के लिए है | This is for study | `for_study` |
| यह study है, पर इस task की नहीं | Study, but not for this task | `aside.title` |
| यह मेरे task में help करता है | It helps my task | `helps` |
| क्या यह study के लिए है? | Is this for study? | `unsure.title` |
| मैं आपका answer याद रखूँगी। | I'll remember your answer. | `remember` |
| हाँ, study के लिए | Yes, study | `yes_study` |
| {app} किस लिए है? | What is {app} for? | `group.title` |
| मैं एक ही बार पूछूँगी। | I'll ask only once. | `group.once` |
| आप इसे dashboard पर change कर सकते हैं। | You can change it on the dashboard. | `group.change` |
| Continue करने के लिए ready हैं? | Ready to continue? | `nudge.title` |
| Continue कीजिए | Continue | `nudge.continue` |
| अभी नहीं | Not now | `not_now` |
| हाँ | Yes | `yes` |
| नहीं | No | `no` |
| ठीक है | OK | `ok` |
| Undo | Undo | `undo` |
| हो गया | Done | `done` |
| शुरू करें | Start | `start` |
| {task} का time हो गया | Time for {task} | `reminder.title` |
| {start} से {end} तक | {start} to {end} | `from_to` |
| {length} बाद | In {length} | `in_minutes` |
| {task} बार-बार टल रहा है | {task} keeps moving | `decide.title` |
| मैं इसे 3 बार move कर चुकी हूँ। | I moved it 3 times already. | `decide.detail` |
| अब क्या करना है? | What should happen now? | `decide.note` |
| अभी करें | Do it now | `decide.now` |
| छोटा करें | Make it smaller | `decide.smaller` |
| छोड़ दें | Drop it | `decide.drop` |
| क्या आपने {task} finish कर लिया? | Did you finish {task}? | `finish.title` |
| काम का यह हिस्सा: {start} से {end} तक | This part of the work: {start} to {end} | `finish.part` |
| Plan था: {start} से {end} तक | Planned for: {start} to {end} | `finish.planned` |
| काम जारी है: {length} और। | Still working: {length} more. | `finish.more` |
| काम जारी है | Still working | `finish.working` |
| आपका दिन बदल गया | Your day changed | `notice.title` |
| {who} ने चुना | Chosen by {who} | `notice.by` |
| {task} अब {time} पर है | {task} moved to {time} | `change.moved` |
| {task} अब {length} का है | {task} shortened to {length} | `change.shortened` |
| {task} drop हो गया | {task} dropped | `change.dropped` |
| {task} miss हो गया | {task} missed | `change.missed` |
| {task} के {length} के लिए जगह नहीं है | No room for {length} of {task} | `change.no_room` |
| {task} के लिए आपका फ़ैसला चाहिए | {task} needs your decision | `change.asking` |
| और {count} बदलाव | {count} more change | `change.more_one` |
| और {count} बदलाव | {count} more changes | `change.more_many` |
| {task} की deadline पहले है | {task} is due first | `why.due_first` |
| आज जगह नहीं बची | no room left today | `why.other_day` |
| अगला खाली समय | the next free time | `why.free` |
| {task} के लिए जगह बनाने को | to make room for {task} | `why.room` |
| दिन बदल गया | the day changed | `why.day` |
| दिन बहुत भरा हुआ है | the day is too full | `why.full` |
| अगले दिनों में जगह नहीं है | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| बंद करें | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| आपका alarm छूट गया | You missed an alarm | `alarm.missed` |
| Laptop sleep में था, या ADA बंद थी। | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| यह {length} तक बजा। | It rang for {length}. | `alarm.rang` |
| भूलना मत | Don't forget | `goals.title` |
| ADA खोलें | Open ADA | `goals.open` |
| इस हफ़्ते | This week | `goals.week` |
| इस महीने | This month | `goals.month` |
| याद रखें | Keep in mind | `goals.mind` |
| और {count} और | and {count} more | `goals.more` |
| आपका हफ़्ता | Your week | `friends.title` |
| आज {name} की {length} पढ़ाई हुई। {need} मिनट और, तो आप बराबरी पर। | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| इस हफ़्ते अब तक: पिछले हफ़्ते से {count} scroll कम। | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| इस हफ़्ते अब तक: पिछले हफ़्ते से {length} ज़्यादा पढ़ाई। | So far this week: {length} more study than last week. | `friends.studied_more` |
| आज {need} मिनट और, तो आप अपने पिछले हफ़्ते के बराबर। | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| लगातार {count} दिन। बहुत बढ़िया। | {count} days in a row. Nice work. | `friends.streak` |
| डैशबोर्ड नहीं खुल रहा | The dashboard can't open | `trouble.title` |
| कोई और प्रोग्राम पोर्ट {port} इस्तेमाल कर रहा है। | Another program uses port {port}. | `trouble.text` |
| Shorts और Reels की लिमिट अब भी काम कर रही है। वह प्रोग्राम बंद करें, फिर ADA को बंद करके दोबारा चालू करें। | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| आपका data खराब हो गया था | Your data was damaged | `data.title` |
| ADA ने {day} की copy वापस लगा दी है। | ADA went back to the copy from {day}. | `data.text` |
| कोई copy नहीं थी, इसलिए ADA खाली शुरू हो रही है। | There was no copy, so ADA starts empty. | `data.none` |
| खराब file अभी भी ADA के folder में है। | The damaged file is still in ADA's folder. | `data.kept` |
| ADA को बंद करके फिर से खोलिए, ताकि वह खुद को ठीक कर सके। | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| आपकी disk लगभग भर गई है | Your disk is almost full | `disk.title` |
| थोड़ी जगह खाली कीजिए, ताकि ADA आपके बदलाव save कर सके। | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA का एक हिस्सा बार-बार रुक रहा है | A part of ADA keeps failing | `part.title` |
| Shorts lock काम नहीं कर रहा है। | The Shorts lock isn't working. | `part.lock` |
| Timetable काम नहीं कर रहा है। | The timetable isn't working. | `part.timetable` |
| Alarm काम नहीं कर रहे हैं। | The alarms aren't working. | `part.alarms` |
| Guard काम नहीं कर रहा है। | The Guard isn't working. | `part.guard` |
| ADA {length} बाद फिर कोशिश करेगी। आप ADA को बंद करके फिर से खोल भी सकते हैं। | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| आज की Sarvam limit पूरी हो गई | Today's Sarvam limit is reached | `calls.title` |
| आज {count} calls हो गईं। ADA कल तक बिना AI के काम करेगी। | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| आप Settings में limit बदल सकते हैं। | You can change the limit in Settings. | `calls.change` |
| {task} अभी बाकी है। | {task} is still left. | `say.left` |
| आज {what} के {length} हो गए | {length} of {what} today | `limit.title` |
| आपकी limit {length} है। | Your limit is {length}. | `limit.detail` |
| {task} के लिए {time} पर रुक जाइए | Stop at {time} for {task} | `stop.title` |
| उसके बाद इसके लिए समय नहीं बचेगा। | After that, there isn't enough free time for it. | `stop.detail` |
| {task} के लिए अब extra समय नहीं बचा | No spare time left for {task} | `spare.title` |
| इसे आगे बढ़ाने पर: {changes} | If you move it: {changes} | `spare.move` |
| इसे किसी और दिन पर नहीं ले जा सकते। | It can't move to a later day. | `spare.cant` |
| अभी शुरू करें | Start now | `start_now` |
| {count} मिनट और | {count} more minutes | `more_minutes` |
| Task आगे बढ़ाएँ | Move the task | `move_task` |
| आज नहीं | Not today | `not_today` |
| आज के लिए इतना {what} काफ़ी है | Enough {what} for today | `cover.title` |
| “{button}” दिन में दो बार चलता है। | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| जवाब दें | Reply | `talk.reply` |
| मैं सुन रही हूँ | I'm listening | `talk.listening` |
| Microphone ज़्यादा से ज़्यादा {count} second के लिए on है। Recording save नहीं होती। | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| भेजें | Send | `talk.send` |
| रद्द करें | Cancel | `talk.cancel` |
| सोचने दीजिए | Let me think | `talk.thinking` |
| आप: {text} | You: {text} | `talk.you` |
| जवाब {who} का है | Answer from {who} | `talk.by` |
| बात करें | Talk | `talk.again` |
| बंद करें | Close | `talk.close` |
| Settings खोलें | Open Settings | `talk.settings` |
| ऐसे ही रहने दें | Leave it as it is | `talk.leave` |
| मुझे कुछ सुनाई नहीं दिया। कुछ नहीं बदला। | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| मैं समझ नहीं पाई। कुछ नहीं बदला। | I didn't get that. Nothing was changed. | `talk.unclear` |
| बात करने के लिए मुझे आपकी Sarvam key चाहिए। उसे Settings में डाल सकते हैं। | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| अभी Sarvam तक नहीं पहुँच पा रही हूँ। कुछ नहीं बदला। | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| आप call में हैं, इसलिए मैं नहीं सुन रही। | You're in a call, so I'm not listening. | `talk.call` |
| मैं microphone इस्तेमाल नहीं कर पा रही। Windows की microphone settings देखिए। | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| यह नहीं हो पाया, इसलिए कुछ नहीं बदला। | That didn't work, so nothing was changed. | `talk.refused` |
| {task} शुरू करें | Start {task} | `talk.start_task` |
| {task} {length} बाद फिर | {task} again in {length} | `talk.snooze` |
| {task} को {time} पर करें | Move {task} to {time} | `talk.move` |
| {task} को बाद के किसी दिन पर करें | Move {task} to a later day | `talk.later` |
| {task} हो गया | {task} is done | `talk.done` |
| {task} हटाएँ | Drop {task} | `talk.drop_task` |
| {task} जोड़ें | Add {task} | `talk.add_task` |
| पढ़ाई शुरू करें | Start studying | `talk.start_study` |
| पढ़ाई रोकें | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} मिनट | {count} minute | `minutes_one` |
| {count} मिनट | {count} minutes | `minutes_many` |
| {count} घंटा | {count} hour | `hours_one` |
| {count} घंटे | {count} hours | `hours_many` |
| कल | tomorrow | `tomorrow` |
| कल | yesterday | `yesterday` |
| सोमवार | Mon | `mon` |
| मंगलवार | Tue | `tue` |
| बुधवार | Wed | `wed` |
| गुरुवार | Thu | `thu` |
| शुक्रवार | Fri | `fri` |
| शनिवार | Sat | `sat` |
| रविवार | Sun | `sun` |

**When ADA has a man's voice,** these are different:

| हिन्दी | English | Name |
|---|---|---|
| मैं आपका answer याद रखूँगा। | I'll remember your answer. | `remember` |
| मैं एक ही बार पूछूँगा। | I'll ask only once. | `group.once` |
| Laptop sleep में था, या ADA बंद था। | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| कोई copy नहीं थी, इसलिए ADA खाली शुरू हो रहा है। | There was no copy, so ADA starts empty. | `data.none` |
| ADA {length} बाद फिर कोशिश करेगा। आप ADA को बंद करके फिर से खोल भी सकते हैं। | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| आज {count} calls हो गईं। ADA कल तक बिना AI के काम करेगा। | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| मैं सुन रहा हूँ | I'm listening | `talk.listening` |
| मैं समझ नहीं पाया। कुछ नहीं बदला। | I didn't get that. Nothing was changed. | `talk.unclear` |
| अभी Sarvam तक नहीं पहुँच पा रहा हूँ। कुछ नहीं बदला। | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| आप call में हैं, इसलिए मैं नहीं सुन रहा। | You're in a call, so I'm not listening. | `talk.call` |
| मैं microphone इस्तेमाल नहीं कर पा रहा। Windows की microphone settings देखिए। | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |

## Bengali

বাংলা, in `bn.json`. ADA's voice is `roopa_bn_conversational`.

| বাংলা | English | Name |
|---|---|---|
| আমি {robot}। {task} আপনার জন্য wait করছে। | {robot} here. {task} is waiting. | `say.lock_task` |
| আমি {robot}। Feed এখন lock আছে। | {robot} here. The feed is locked. | `say.lock` |
| {task}-এর time হয়ে গেছে। | it's time for {task}. | `say.reminder` |
| Continue করবেন? | Continue? | `say.continue` |
| আমি {task}-টা ছোট করে দিয়েছি। | I made {task} shorter. | `say.shortened` |
| আমি {task}-টা drop করে দিয়েছি। | I dropped {task}. | `say.dropped` |
| আপনি {task}-টা {position}-এ pause করেছিলেন। | You paused {task} at {position}. | `paused.task_at` |
| আপনি {task}-টা pause করেছিলেন। | You paused {task}. | `paused.task` |
| আপনি আপনার study video-টা {position}-এ pause করেছিলেন। | You paused your study video at {position}. | `paused.video_at` |
| আপনি আপনার study video-টা pause করেছিলেন। | You paused your study video. | `paused.video` |
| Feed lock হয়ে গেছে | Feed locked | `lock.title` |
| Shorts আর Reels আবার {time}-এ খুলবে। | Shorts and Reels open again at {time}. | `lock.until` |
| আমার task-এ ফিরি | Back to my task | `lock.back` |
| এই tab-টা close করুন | Close this tab | `lock.close` |
| এরপর: {task} | Next: {task} | `next` |
| কোনো task set নেই। ADA-র dashboard থেকে একটা add করুন। | No task set. Add one from ADA's dashboard. | `no_task` |
| আমি ADA | ADA here | `entry.title` |
| আপনার {count}টা scroll বাকি আছে। | You have {count} scroll left. | `entry.left_one` |
| আপনার {count}টা scroll বাকি আছে। | You have {count} scrolls left. | `entry.left_many` |
| Task start করুন | Start task | `start_task` |
| আমার এই video-টা লাগবে | I need this video | `need_video` |
| এটা একটা distraction মনে হচ্ছে | This looks like a distraction | `distraction.title` |
| এটা study-র জন্য | This is for study | `for_study` |
| এটা study, কিন্তু এই task-এর না | Study, but not for this task | `aside.title` |
| এটা আমার task-এ help করে | It helps my task | `helps` |
| এটা কি study-র জন্য? | Is this for study? | `unsure.title` |
| আমি আপনার answer-টা মনে রাখবো। | I'll remember your answer. | `remember` |
| হ্যাঁ, study-র জন্য | Yes, study | `yes_study` |
| {app} কীসের জন্য? | What is {app} for? | `group.title` |
| আমি একবারই জিজ্ঞাসা করবো। | I'll ask only once. | `group.once` |
| আপনি dashboard-এ এটা change করতে পারেন। | You can change it on the dashboard. | `group.change` |
| Continue করতে ready? | Ready to continue? | `nudge.title` |
| Continue করুন | Continue | `nudge.continue` |
| এখন না | Not now | `not_now` |
| হ্যাঁ | Yes | `yes` |
| না | No | `no` |
| ঠিক আছে | OK | `ok` |
| Undo | Undo | `undo` |
| হয়ে গেছে | Done | `done` |
| শুরু করুন | Start | `start` |
| {task}-এর time হয়ে গেছে | Time for {task} | `reminder.title` |
| {start} থেকে {end} | {start} to {end} | `from_to` |
| {length} পরে | In {length} | `in_minutes` |
| {task} বারবার পিছিয়ে যাচ্ছে | {task} keeps moving | `decide.title` |
| আমি এটা 3 বার move করেছি। | I moved it 3 times already. | `decide.detail` |
| এখন কী করবেন? | What should happen now? | `decide.note` |
| এখনই করি | Do it now | `decide.now` |
| ছোট করুন | Make it smaller | `decide.smaller` |
| বাদ দিন | Drop it | `decide.drop` |
| আপনি কি {task}-টা finish করেছেন? | Did you finish {task}? | `finish.title` |
| কাজের এই অংশ: {start} থেকে {end} | This part of the work: {start} to {end} | `finish.part` |
| Plan ছিল: {start} থেকে {end} | Planned for: {start} to {end} | `finish.planned` |
| কাজ চলছে: আরও {length}। | Still working: {length} more. | `finish.more` |
| কাজ চলছে | Still working | `finish.working` |
| আপনার দিনটা বদলে গেছে | Your day changed | `notice.title` |
| {who} বেছেছে | Chosen by {who} | `notice.by` |
| {task} এখন {time}-এ | {task} moved to {time} | `change.moved` |
| {task} এখন {length}-এর | {task} shortened to {length} | `change.shortened` |
| {task} drop হয়ে গেছে | {task} dropped | `change.dropped` |
| {task} miss হয়ে গেছে | {task} missed | `change.missed` |
| {task}-এর {length}-এর জন্য জায়গা নেই | No room for {length} of {task} | `change.no_room` |
| {task} নিয়ে আপনার সিদ্ধান্ত চাই | {task} needs your decision | `change.asking` |
| আরও {count}টা বদল | {count} more change | `change.more_one` |
| আরও {count}টা বদল | {count} more changes | `change.more_many` |
| {task}-এর deadline আগে | {task} is due first | `why.due_first` |
| আজ আর জায়গা নেই | no room left today | `why.other_day` |
| পরের ফাঁকা সময় | the next free time | `why.free` |
| {task}-এর জন্য জায়গা করতে | to make room for {task} | `why.room` |
| দিনটা বদলে গেছে | the day changed | `why.day` |
| দিনটা খুব ভর্তি | the day is too full | `why.full` |
| সামনের কয়েক দিনে জায়গা নেই | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| বন্ধ করুন | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| আপনার একটা alarm miss হয়ে গেছে | You missed an alarm | `alarm.missed` |
| Laptop sleep-এ ছিল, অথবা ADA বন্ধ ছিল। | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| এটা {length} ধরে বেজেছে। | It rang for {length}. | `alarm.rang` |
| ভুলবেন না | Don't forget | `goals.title` |
| ADA খুলুন | Open ADA | `goals.open` |
| এই সপ্তাহে | This week | `goals.week` |
| এই মাসে | This month | `goals.month` |
| মনে রাখবেন | Keep in mind | `goals.mind` |
| আর আরও {count}টা | and {count} more | `goals.more` |
| আপনার সপ্তাহ | Your week | `friends.title` |
| আজ {name} {length} পড়াশোনা করেছেন। আর {need} মিনিট হলেই আপনি সমান সমান। | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| এই সপ্তাহে এখন পর্যন্ত: গত সপ্তাহের চেয়ে {count}টা scroll কম। | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| এই সপ্তাহে এখন পর্যন্ত: গত সপ্তাহের চেয়ে {length} বেশি পড়াশোনা। | So far this week: {length} more study than last week. | `friends.studied_more` |
| আজ আর {need} মিনিট হলেই আপনি নিজের গত সপ্তাহের সমান। | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| টানা {count} দিন। খুব ভালো। | {count} days in a row. Nice work. | `friends.streak` |
| ড্যাশবোর্ড খুলছে না | The dashboard can't open | `trouble.title` |
| অন্য একটা প্রোগ্রাম পোর্ট {port} ব্যবহার করছে। | Another program uses port {port}. | `trouble.text` |
| Shorts আর Reels-এর লিমিট এখনও কাজ করছে। ওই প্রোগ্রামটা বন্ধ করুন, তারপর ADA বন্ধ করে আবার চালু করুন। | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| আপনার data নষ্ট হয়ে গিয়েছিল | Your data was damaged | `data.title` |
| ADA {day}-এর copy ফিরিয়ে এনেছে। | ADA went back to the copy from {day}. | `data.text` |
| কোনো copy ছিল না, তাই ADA খালি অবস্থায় শুরু হচ্ছে। | There was no copy, so ADA starts empty. | `data.none` |
| নষ্ট file-টি এখনও ADA-র folder-এ আছে। | The damaged file is still in ADA's folder. | `data.kept` |
| ADA বন্ধ করে আবার খুলুন, তাহলে এটি নিজেকে ঠিক করতে পারবে। | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| আপনার disk প্রায় ভরে গেছে | Your disk is almost full | `disk.title` |
| কিছু জায়গা খালি করুন, নইলে ADA আপনার পরিবর্তন save করতে পারবে না। | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA-র একটি অংশ বারবার থেমে যাচ্ছে | A part of ADA keeps failing | `part.title` |
| Shorts lock কাজ করছে না। | The Shorts lock isn't working. | `part.lock` |
| Timetable কাজ করছে না। | The timetable isn't working. | `part.timetable` |
| Alarm কাজ করছে না। | The alarms aren't working. | `part.alarms` |
| Guard কাজ করছে না। | The Guard isn't working. | `part.guard` |
| ADA {length} পরে আবার চেষ্টা করবে। আপনি ADA বন্ধ করে আবার খুলতেও পারেন। | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| আজকের Sarvam limit শেষ | Today's Sarvam limit is reached | `calls.title` |
| আজ {count}টি call হয়েছে। ADA কাল পর্যন্ত AI ছাড়াই চলবে। | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| Settings-এ limit বদলাতে পারেন। | You can change the limit in Settings. | `calls.change` |
| {task} এখনও বাকি আছে। | {task} is still left. | `say.left` |
| আজ {what} {length} হয়ে গেছে | {length} of {what} today | `limit.title` |
| আপনার limit {length}। | Your limit is {length}. | `limit.detail` |
| {task}-এর জন্য {time}-এ থামুন | Stop at {time} for {task} | `stop.title` |
| তার পরে এটার জন্য যথেষ্ট সময় থাকবে না। | After that, there isn't enough free time for it. | `stop.detail` |
| {task}-এর জন্য আর বাড়তি সময় নেই | No spare time left for {task} | `spare.title` |
| এটা সরালে: {changes} | If you move it: {changes} | `spare.move` |
| এটা অন্য দিনে সরানো যাবে না। | It can't move to a later day. | `spare.cant` |
| এখনই শুরু করুন | Start now | `start_now` |
| আরও {count} মিনিট | {count} more minutes | `more_minutes` |
| Task-টা সরান | Move the task | `move_task` |
| আজ না | Not today | `not_today` |
| আজকের মতো {what} যথেষ্ট হয়েছে | Enough {what} for today | `cover.title` |
| “{button}” দিনে দুবার কাজ করে। | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| উত্তর দিন | Reply | `talk.reply` |
| আমি শুনছি | I'm listening | `talk.listening` |
| Microphone সর্বাধিক {count} সেকেন্ড চালু থাকে। Recording save হয় না। | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| পাঠান | Send | `talk.send` |
| বাতিল | Cancel | `talk.cancel` |
| একটু ভাবি | Let me think | `talk.thinking` |
| আপনি: {text} | You: {text} | `talk.you` |
| উত্তর দিয়েছে {who} | Answer from {who} | `talk.by` |
| কথা বলুন | Talk | `talk.again` |
| বন্ধ করুন | Close | `talk.close` |
| Settings খুলুন | Open Settings | `talk.settings` |
| যেমন আছে থাক | Leave it as it is | `talk.leave` |
| আমি কোনো কথা শুনতে পাইনি। কিছু বদলায়নি। | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| আমি বুঝতে পারিনি। কিছু বদলায়নি। | I didn't get that. Nothing was changed. | `talk.unclear` |
| কথা বলতে আমার আপনার Sarvam key লাগবে। Settings-এ দিতে পারেন। | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| এখন Sarvam-এ পৌঁছাতে পারছি না। কিছু বদলায়নি। | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| আপনি call-এ আছেন, তাই আমি শুনছি না। | You're in a call, so I'm not listening. | `talk.call` |
| আমি microphone ব্যবহার করতে পারছি না। Windows-এর microphone settings দেখুন। | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| এটা হলো না, তাই কিছু বদলায়নি। | That didn't work, so nothing was changed. | `talk.refused` |
| {task} শুরু করুন | Start {task} | `talk.start_task` |
| {task} {length} পরে আবার | {task} again in {length} | `talk.snooze` |
| {task} {time}-এ সরান | Move {task} to {time} | `talk.move` |
| {task} পরের কোনো দিনে সরান | Move {task} to a later day | `talk.later` |
| {task} হয়ে গেছে | {task} is done | `talk.done` |
| {task} বাদ দিন | Drop {task} | `talk.drop_task` |
| {task} যোগ করুন | Add {task} | `talk.add_task` |
| পড়া শুরু করুন | Start studying | `talk.start_study` |
| পড়া থামান | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} মিনিট | {count} minute | `minutes_one` |
| {count} মিনিট | {count} minutes | `minutes_many` |
| {count} ঘণ্টা | {count} hour | `hours_one` |
| {count} ঘণ্টা | {count} hours | `hours_many` |
| কাল | tomorrow | `tomorrow` |
| গতকাল | yesterday | `yesterday` |
| সোমবার | Mon | `mon` |
| মঙ্গলবার | Tue | `tue` |
| বুধবার | Wed | `wed` |
| বৃহস্পতিবার | Thu | `thu` |
| শুক্রবার | Fri | `fri` |
| শনিবার | Sat | `sat` |
| রবিবার | Sun | `sun` |

## Tamil

தமிழ், in `ta.json`. ADA's voice is `nila_ta_customer`.

| தமிழ் | English | Name |
|---|---|---|
| நான் {robot}. {task} உங்களுக்காக wait பண்ணுது. | {robot} here. {task} is waiting. | `say.lock_task` |
| நான் {robot}. Feed இப்போ lock ஆகியிருக்கு. | {robot} here. The feed is locked. | `say.lock` |
| {task}-க்கு time ஆச்சு. | it's time for {task}. | `say.reminder` |
| Continue பண்ணலாமா? | Continue? | `say.continue` |
| நான் {task}-அ சின்னதா ஆக்கிட்டேன். | I made {task} shorter. | `say.shortened` |
| நான் {task}-அ drop பண்ணிட்டேன். | I dropped {task}. | `say.dropped` |
| நீங்க {task}-அ {position}-ல pause பண்ணீங்க. | You paused {task} at {position}. | `paused.task_at` |
| நீங்க {task}-அ pause பண்ணீங்க. | You paused {task}. | `paused.task` |
| நீங்க உங்க study video-வ {position}-ல pause பண்ணீங்க. | You paused your study video at {position}. | `paused.video_at` |
| நீங்க உங்க study video-வ pause பண்ணீங்க. | You paused your study video. | `paused.video` |
| Feed lock ஆயிடுச்சு | Feed locked | `lock.title` |
| Shorts-ம் Reels-ம் {time}-க்கு திரும்ப open ஆகும். | Shorts and Reels open again at {time}. | `lock.until` |
| என் task-க்கு திரும்பு | Back to my task | `lock.back` |
| இந்த tab-அ close பண்ணுங்க | Close this tab | `lock.close` |
| அடுத்தது: {task} | Next: {task} | `next` |
| எந்த task-ம் set பண்ணல. ADA-வோட dashboard-ல இருந்து ஒண்ண add பண்ணுங்க. | No task set. Add one from ADA's dashboard. | `no_task` |
| நான் ADA | ADA here | `entry.title` |
| உங்ககிட்ட இன்னும் {count} scroll இருக்கு. | You have {count} scroll left. | `entry.left_one` |
| உங்ககிட்ட இன்னும் {count} scrolls இருக்கு. | You have {count} scrolls left. | `entry.left_many` |
| Task-அ start பண்ணுங்க | Start task | `start_task` |
| எனக்கு இந்த video வேணும் | I need this video | `need_video` |
| இது ஒரு distraction மாதிரி இருக்கு | This looks like a distraction | `distraction.title` |
| இது study-க்காக | This is for study | `for_study` |
| இது study தான், ஆனா இந்த task-க்கு இல்ல | Study, but not for this task | `aside.title` |
| இது என் task-க்கு help பண்ணும் | It helps my task | `helps` |
| இது study-க்காகவா? | Is this for study? | `unsure.title` |
| நான் உங்க answer-அ remember பண்ணி வச்சுக்கறேன். | I'll remember your answer. | `remember` |
| ஆமா, study-க்காக | Yes, study | `yes_study` |
| {app} எதுக்கு? | What is {app} for? | `group.title` |
| நான் ஒரு தடவ மட்டும் தான் கேப்பேன். | I'll ask only once. | `group.once` |
| நீங்க dashboard-ல இத change பண்ணிக்கலாம். | You can change it on the dashboard. | `group.change` |
| Continue பண்ண ready-ஆ? | Ready to continue? | `nudge.title` |
| Continue பண்ணுங்க | Continue | `nudge.continue` |
| இப்ப இல்ல | Not now | `not_now` |
| ஆம் | Yes | `yes` |
| இல்லை | No | `no` |
| சரி | OK | `ok` |
| Undo | Undo | `undo` |
| முடிஞ்சிடுச்சு | Done | `done` |
| ஆரம்பிக்கலாம் | Start | `start` |
| {task}-க்கு time ஆச்சு | Time for {task} | `reminder.title` |
| {start} முதல் {end} வரை | {start} to {end} | `from_to` |
| {length} கழிச்சு | In {length} | `in_minutes` |
| {task} திரும்பத் திரும்ப தள்ளிப் போகுது | {task} keeps moving | `decide.title` |
| நான் இத 3 தடவ move பண்ணிட்டேன். | I moved it 3 times already. | `decide.detail` |
| இப்போ என்ன பண்ணலாம்? | What should happen now? | `decide.note` |
| இப்பவே பண்றேன் | Do it now | `decide.now` |
| சின்னதா ஆக்கு | Make it smaller | `decide.smaller` |
| விட்டுடு | Drop it | `decide.drop` |
| நீங்க {task} முடிச்சிட்டீங்களா? | Did you finish {task}? | `finish.title` |
| வேலையோட இந்த பகுதி: {start} முதல் {end} வரை | This part of the work: {start} to {end} | `finish.part` |
| Plan: {start} முதல் {end} வரை | Planned for: {start} to {end} | `finish.planned` |
| வேலை நடக்குது: இன்னும் {length}. | Still working: {length} more. | `finish.more` |
| வேலை நடக்குது | Still working | `finish.working` |
| உங்க day மாறிடுச்சு | Your day changed | `notice.title` |
| {who} தேர்ந்தெடுத்தது | Chosen by {who} | `notice.by` |
| {task} இப்போ {time}-க்கு | {task} moved to {time} | `change.moved` |
| {task} இப்போ {length} தான் | {task} shortened to {length} | `change.shortened` |
| {task} drop ஆயிடுச்சு | {task} dropped | `change.dropped` |
| {task} miss ஆயிடுச்சு | {task} missed | `change.missed` |
| {task}-ஓட {length}-க்கு இடமில்ல | No room for {length} of {task} | `change.no_room` |
| {task}-க்கு உங்க முடிவு வேணும் | {task} needs your decision | `change.asking` |
| இன்னும் {count} மாற்றம் | {count} more change | `change.more_one` |
| இன்னும் {count} மாற்றங்கள் | {count} more changes | `change.more_many` |
| {task}-ஓட deadline முதல்ல வருது | {task} is due first | `why.due_first` |
| இன்னைக்கு இடமில்ல | no room left today | `why.other_day` |
| அடுத்த free time | the next free time | `why.free` |
| {task}-க்கு இடம் கொடுக்க | to make room for {task} | `why.room` |
| நாள் மாறிடுச்சு | the day changed | `why.day` |
| இன்னைக்கு ரொம்ப busy | the day is too full | `why.full` |
| அடுத்த சில நாள்ல இடமில்ல | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| நிறுத்துங்க | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| ஒரு alarm miss ஆயிடுச்சு | You missed an alarm | `alarm.missed` |
| Laptop sleep-ல இருந்துச்சு, இல்லன்னா ADA close ஆகியிருந்துச்சு. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| அது {length} அடிச்சுது. | It rang for {length}. | `alarm.rang` |
| மறந்துடாதீங்க | Don't forget | `goals.title` |
| ADA-வ திற | Open ADA | `goals.open` |
| இந்த வாரம் | This week | `goals.week` |
| இந்த மாசம் | This month | `goals.month` |
| மனசுல வச்சுக்கோங்க | Keep in mind | `goals.mind` |
| இன்னும் {count} | and {count} more | `goals.more` |
| உங்கள் வாரம் | Your week | `friends.title` |
| {name} இன்னைக்கு {length} படிச்சிருக்காங்க. இன்னும் {need} நிமிடம் படிச்சா நீங்களும் சமம். | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| இந்த வாரம் இதுவரை: போன வாரத்தை விட {count} scroll குறைவு. | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| இந்த வாரம் இதுவரை: போன வாரத்தை விட {length} அதிகமா படிச்சிருக்கீங்க. | So far this week: {length} more study than last week. | `friends.studied_more` |
| இன்னைக்கு இன்னும் {need} நிமிடம் படிச்சா உங்க போன வாரத்துக்கு சமம். | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| தொடர்ந்து {count} நாள். ரொம்ப நல்லா இருக்கு. | {count} days in a row. Nice work. | `friends.streak` |
| டாஷ்போர்டு திறக்கவில்லை | The dashboard can't open | `trouble.title` |
| வேறொரு புரோகிராம் போர்ட் {port}-ஐப் பயன்படுத்துகிறது. | Another program uses port {port}. | `trouble.text` |
| Shorts, Reels வரம்பு இன்னும் வேலை செய்கிறது. அந்த புரோகிராமை மூடிவிட்டு, ADA-வை மூடி மீண்டும் தொடங்குங்கள். | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| உங்கள் data சேதமடைந்திருந்தது | Your data was damaged | `data.title` |
| ADA {day} அன்று எடுத்த copy-க்குத் திரும்பியது. | ADA went back to the copy from {day}. | `data.text` |
| எந்த copy-யும் இல்லை, அதனால் ADA காலியாகத் தொடங்குகிறது. | There was no copy, so ADA starts empty. | `data.none` |
| சேதமடைந்த file இன்னும் ADA-வின் folder-இல் உள்ளது. | The damaged file is still in ADA's folder. | `data.kept` |
| ADA-வை மூடி மீண்டும் திறங்கள், அப்போது அது தன்னைச் சரிசெய்துகொள்ளும். | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| உங்கள் disk கிட்டத்தட்ட நிரம்பிவிட்டது | Your disk is almost full | `disk.title` |
| கொஞ்சம் இடத்தைக் காலி செய்யுங்கள், இல்லையென்றால் ADA-வால் உங்கள் மாற்றங்களை save செய்ய முடியாது. | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA-வின் ஒரு பகுதி அடிக்கடி நின்றுவிடுகிறது | A part of ADA keeps failing | `part.title` |
| Shorts lock வேலை செய்யவில்லை. | The Shorts lock isn't working. | `part.lock` |
| Timetable வேலை செய்யவில்லை. | The timetable isn't working. | `part.timetable` |
| Alarm வேலை செய்யவில்லை. | The alarms aren't working. | `part.alarms` |
| Guard வேலை செய்யவில்லை. | The Guard isn't working. | `part.guard` |
| ADA {length} கழித்து மீண்டும் முயற்சிக்கும். நீங்கள் ADA-வை மூடி மீண்டும் திறக்கலாம். | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| இன்றைய Sarvam limit முடிந்தது | Today's Sarvam limit is reached | `calls.title` |
| இன்று {count} calls ஆகிவிட்டன. நாளை வரை ADA AI இல்லாமல் வேலை செய்யும். | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| Settings-இல் limit-ஐ மாற்றலாம். | You can change the limit in Settings. | `calls.change` |
| {task} இன்னும் பாக்கி இருக்கு. | {task} is still left. | `say.left` |
| இன்னைக்கு {what} {length} ஆயிடுச்சு | {length} of {what} today | `limit.title` |
| உங்க limit {length}. | Your limit is {length}. | `limit.detail` |
| {task}-க்காக {time}-க்கு நிறுத்துங்க | Stop at {time} for {task} | `stop.title` |
| அதுக்கு அப்புறம் இதுக்கு போதுமான time இருக்காது. | After that, there isn't enough free time for it. | `stop.detail` |
| {task}-க்கு இனி extra time இல்ல | No spare time left for {task} | `spare.title` |
| இதை மாத்தினா: {changes} | If you move it: {changes} | `spare.move` |
| இதை வேற நாளுக்கு மாத்த முடியாது. | It can't move to a later day. | `spare.cant` |
| இப்பவே ஆரம்பிங்க | Start now | `start_now` |
| இன்னும் {count} நிமிடங்கள் | {count} more minutes | `more_minutes` |
| Task-அ மாத்துங்க | Move the task | `move_task` |
| இன்னைக்கு வேண்டாம் | Not today | `not_today` |
| இன்னைக்கு {what} போதும் | Enough {what} for today | `cover.title` |
| “{button}” ஒரு நாளைக்கு ரெண்டு தடவை வேலை செய்யும். | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| பதில் சொல்லுங்க | Reply | `talk.reply` |
| நான் கேட்டுட்டு இருக்கேன் | I'm listening | `talk.listening` |
| Microphone அதிகபட்சம் {count} second on-ல இருக்கும். Recording save ஆகாது. | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| அனுப்புங்க | Send | `talk.send` |
| ரத்து செய் | Cancel | `talk.cancel` |
| யோசிக்கிறேன் | Let me think | `talk.thinking` |
| நீங்க: {text} | You: {text} | `talk.you` |
| பதில்: {who} | Answer from {who} | `talk.by` |
| பேசுங்க | Talk | `talk.again` |
| மூடு | Close | `talk.close` |
| Settings திறங்க | Open Settings | `talk.settings` |
| இப்படியே இருக்கட்டும் | Leave it as it is | `talk.leave` |
| எனக்கு எதுவும் கேக்கல. எதுவும் மாறல. | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| எனக்கு புரியல. எதுவும் மாறல. | I didn't get that. Nothing was changed. | `talk.unclear` |
| பேச உங்க Sarvam key வேணும். Settings-ல சேர்க்கலாம். | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| இப்போ Sarvam-ஐ அடைய முடியல. எதுவும் மாறல. | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| நீங்க call-ல இருக்கீங்க, அதனால நான் கேக்கல. | You're in a call, so I'm not listening. | `talk.call` |
| என்னால microphone பயன்படுத்த முடியல. Windows microphone settings பாருங்க. | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| அது நடக்கல, அதனால எதுவும் மாறல. | That didn't work, so nothing was changed. | `talk.refused` |
| {task} தொடங்கு | Start {task} | `talk.start_task` |
| {task} {length} கழிச்சு மறுபடி | {task} again in {length} | `talk.snooze` |
| {task}-ஐ {time}-க்கு மாத்து | Move {task} to {time} | `talk.move` |
| {task}-ஐ வேற நாளுக்கு மாத்து | Move {task} to a later day | `talk.later` |
| {task} முடிஞ்சுது | {task} is done | `talk.done` |
| {task}-ஐ நீக்கு | Drop {task} | `talk.drop_task` |
| {task} சேர் | Add {task} | `talk.add_task` |
| படிக்க தொடங்கு | Start studying | `talk.start_study` |
| படிப்பை நிறுத்து | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} நிமிடம் | {count} minute | `minutes_one` |
| {count} நிமிடங்கள் | {count} minutes | `minutes_many` |
| {count} மணி நேரம் | {count} hour | `hours_one` |
| {count} மணி நேரம் | {count} hours | `hours_many` |
| நாளை | tomorrow | `tomorrow` |
| நேற்று | yesterday | `yesterday` |
| திங்கள் | Mon | `mon` |
| செவ்வாய் | Tue | `tue` |
| புதன் | Wed | `wed` |
| வியாழன் | Thu | `thu` |
| வெள்ளி | Fri | `fri` |
| சனி | Sat | `sat` |
| ஞாயிறு | Sun | `sun` |

## Telugu

తెలుగు, in `te.json`. ADA's voice is `sravani_te_companion`.

| తెలుగు | English | Name |
|---|---|---|
| నేను {robot}. {task} మీ కోసం wait చేస్తోంది. | {robot} here. {task} is waiting. | `say.lock_task` |
| నేను {robot}. Feed ఇప్పుడు lock అయింది. | {robot} here. The feed is locked. | `say.lock` |
| {task} time అయింది. | it's time for {task}. | `say.reminder` |
| Continue చేద్దామా? | Continue? | `say.continue` |
| నేను {task}-ని చిన్నది చేశాను. | I made {task} shorter. | `say.shortened` |
| నేను {task} drop చేశాను. | I dropped {task}. | `say.dropped` |
| మీరు {task}-ని {position} దగ్గర pause చేశారు. | You paused {task} at {position}. | `paused.task_at` |
| మీరు {task}-ని pause చేశారు. | You paused {task}. | `paused.task` |
| మీరు మీ study video-ని {position} దగ్గర pause చేశారు. | You paused your study video at {position}. | `paused.video_at` |
| మీరు మీ study video-ని pause చేశారు. | You paused your study video. | `paused.video` |
| Feed lock అయింది | Feed locked | `lock.title` |
| Shorts, Reels {time}-కి మళ్ళీ open అవుతాయి. | Shorts and Reels open again at {time}. | `lock.until` |
| నా task-కి తిరిగి | Back to my task | `lock.back` |
| ఈ tab close చేయండి | Close this tab | `lock.close` |
| తర్వాత: {task} | Next: {task} | `next` |
| Task ఏమీ set చేయలేదు. ADA dashboard నుండి ఒకటి add చేయండి. | No task set. Add one from ADA's dashboard. | `no_task` |
| నేను ADA | ADA here | `entry.title` |
| మీకు ఇంకా {count} scroll ఉంది. | You have {count} scroll left. | `entry.left_one` |
| మీకు ఇంకా {count} scrolls ఉన్నాయి. | You have {count} scrolls left. | `entry.left_many` |
| Task start చేయండి | Start task | `start_task` |
| నాకు ఈ video కావాలి | I need this video | `need_video` |
| ఇది distraction లాగా ఉంది | This looks like a distraction | `distraction.title` |
| ఇది study కోసం | This is for study | `for_study` |
| ఇది study-నే, కానీ ఈ task కోసం కాదు | Study, but not for this task | `aside.title` |
| ఇది నా task-కి help చేస్తుంది | It helps my task | `helps` |
| ఇది study కోసమా? | Is this for study? | `unsure.title` |
| మీ answer నాకు గుర్తు ఉంటుంది. | I'll remember your answer. | `remember` |
| అవును, study కోసం | Yes, study | `yes_study` |
| {app} దేనికి? | What is {app} for? | `group.title` |
| ఒక్కసారి మాత్రమే అడుగుతాను. | I'll ask only once. | `group.once` |
| మీరు dashboard-లో change చేసుకోవచ్చు. | You can change it on the dashboard. | `group.change` |
| ఇంకా continue చేయడానికి ready-గా ఉన్నారా? | Ready to continue? | `nudge.title` |
| Continue చేయండి | Continue | `nudge.continue` |
| ఇప్పుడు కాదు | Not now | `not_now` |
| అవును | Yes | `yes` |
| లేదు | No | `no` |
| సరే | OK | `ok` |
| Undo | Undo | `undo` |
| అయిపోయింది | Done | `done` |
| మొదలుపెట్టండి | Start | `start` |
| {task} time అయింది | Time for {task} | `reminder.title` |
| {start} నుండి {end} వరకు | {start} to {end} | `from_to` |
| {length} ఆగి | In {length} | `in_minutes` |
| {task} మళ్ళీ మళ్ళీ వాయిదా పడుతోంది | {task} keeps moving | `decide.title` |
| నేను దీన్ని ఇప్పటికే 3 సార్లు move చేశాను. | I moved it 3 times already. | `decide.detail` |
| ఇప్పుడు ఏం చేద్దాం? | What should happen now? | `decide.note` |
| ఇప్పుడే చేస్తాను | Do it now | `decide.now` |
| చిన్నది చేయండి | Make it smaller | `decide.smaller` |
| వదిలేయండి | Drop it | `decide.drop` |
| మీరు {task} complete చేశారా? | Did you finish {task}? | `finish.title` |
| పనిలో ఈ భాగం: {start} నుండి {end} వరకు | This part of the work: {start} to {end} | `finish.part` |
| Plan: {start} నుండి {end} వరకు | Planned for: {start} to {end} | `finish.planned` |
| పని జరుగుతోంది: ఇంకా {length}. | Still working: {length} more. | `finish.more` |
| పని జరుగుతోంది | Still working | `finish.working` |
| మీ రోజు మారింది | Your day changed | `notice.title` |
| {who} ఎంచుకుంది | Chosen by {who} | `notice.by` |
| {task} ఇప్పుడు {time}-కి | {task} moved to {time} | `change.moved` |
| {task} ఇప్పుడు {length} మాత్రమే | {task} shortened to {length} | `change.shortened` |
| {task} drop అయిపోయింది | {task} dropped | `change.dropped` |
| {task} miss అయ్యింది | {task} missed | `change.missed` |
| {task} యొక్క {length}-కి చోటు లేదు | No room for {length} of {task} | `change.no_room` |
| {task}-కి మీ నిర్ణయం కావాలి | {task} needs your decision | `change.asking` |
| ఇంకా {count} మార్పు | {count} more change | `change.more_one` |
| ఇంకా {count} మార్పులు | {count} more changes | `change.more_many` |
| {task} deadline ముందు ఉంది | {task} is due first | `why.due_first` |
| ఈ రోజు చోటు లేదు | no room left today | `why.other_day` |
| తర్వాతి free time | the next free time | `why.free` |
| {task} కోసం చోటు చేయడానికి | to make room for {task} | `why.room` |
| రోజు మారింది | the day changed | `why.day` |
| రోజు చాలా నిండిపోయింది | the day is too full | `why.full` |
| రాబోయే రోజుల్లో చోటు లేదు | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| ఆపేయండి | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| మీ alarm miss అయింది | You missed an alarm | `alarm.missed` |
| Laptop sleep-లో ఉంది, లేదా ADA close అయి ఉంది. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| అది {length} మోగింది. | It rang for {length}. | `alarm.rang` |
| మర్చిపోకండి | Don't forget | `goals.title` |
| ADA తెరవండి | Open ADA | `goals.open` |
| ఈ వారం | This week | `goals.week` |
| ఈ నెల | This month | `goals.month` |
| గుర్తుపెట్టుకోండి | Keep in mind | `goals.mind` |
| ఇంకా {count} | and {count} more | `goals.more` |
| మీ వారం | Your week | `friends.title` |
| {name} ఈ రోజు {length} చదివారు. ఇంకో {need} నిమిషాలు చదివితే మీరూ సమానం. | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| ఈ వారం ఇప్పటివరకు: పోయిన వారం కంటే {count} scrolls తక్కువ. | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| ఈ వారం ఇప్పటివరకు: పోయిన వారం కంటే {length} ఎక్కువ చదివారు. | So far this week: {length} more study than last week. | `friends.studied_more` |
| ఈ రోజు ఇంకో {need} నిమిషాలు చదివితే మీ పోయిన వారంతో సమానం. | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| వరుసగా {count} రోజులు. చాలా బాగుంది. | {count} days in a row. Nice work. | `friends.streak` |
| డాష్‌బోర్డ్ తెరుచుకోవడం లేదు | The dashboard can't open | `trouble.title` |
| వేరే ప్రోగ్రామ్ పోర్ట్ {port} వాడుతోంది. | Another program uses port {port}. | `trouble.text` |
| Shorts, Reels లిమిట్ ఇంకా పనిచేస్తోంది. ఆ ప్రోగ్రామ్ మూసి, ADA ని మూసి మళ్ళీ మొదలుపెట్టండి. | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| మీ data పాడైపోయింది | Your data was damaged | `data.title` |
| ADA {day} నాటి copy కి తిరిగి వెళ్లింది. | ADA went back to the copy from {day}. | `data.text` |
| ఏ copy లేదు, కాబట్టి ADA ఖాళీగా మొదలవుతోంది. | There was no copy, so ADA starts empty. | `data.none` |
| పాడైన file ఇంకా ADA folder లో ఉంది. | The damaged file is still in ADA's folder. | `data.kept` |
| ADA ని మూసి మళ్లీ తెరవండి, అప్పుడు అది తనను తాను సరిచేసుకుంటుంది. | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| మీ disk దాదాపు నిండిపోయింది | Your disk is almost full | `disk.title` |
| కొంత ఖాళీ చేయండి, లేకపోతే ADA మీ మార్పులను save చేయలేదు. | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA లో ఒక భాగం పదే పదే ఆగిపోతోంది | A part of ADA keeps failing | `part.title` |
| Shorts lock పని చేయడం లేదు. | The Shorts lock isn't working. | `part.lock` |
| Timetable పని చేయడం లేదు. | The timetable isn't working. | `part.timetable` |
| Alarm లు పని చేయడం లేదు. | The alarms aren't working. | `part.alarms` |
| Guard పని చేయడం లేదు. | The Guard isn't working. | `part.guard` |
| ADA {length} తర్వాత మళ్లీ ప్రయత్నిస్తుంది. మీరు ADA ని మూసి మళ్లీ తెరవవచ్చు కూడా. | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| ఈరోజు Sarvam limit పూర్తయింది | Today's Sarvam limit is reached | `calls.title` |
| ఈరోజు {count} calls అయ్యాయి. రేపటి వరకు ADA AI లేకుండా పని చేస్తుంది. | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| Settings లో limit మార్చవచ్చు. | You can change the limit in Settings. | `calls.change` |
| {task} ఇంకా మిగిలి ఉంది. | {task} is still left. | `say.left` |
| ఈ రోజు {what} {length} అయ్యాయి | {length} of {what} today | `limit.title` |
| మీ limit {length}. | Your limit is {length}. | `limit.detail` |
| {task} కోసం {time}-కి ఆపేయండి | Stop at {time} for {task} | `stop.title` |
| ఆ తర్వాత దీనికి సరిపడా time ఉండదు. | After that, there isn't enough free time for it. | `stop.detail` |
| {task}-కి ఇక extra time లేదు | No spare time left for {task} | `spare.title` |
| దీన్ని మారిస్తే: {changes} | If you move it: {changes} | `spare.move` |
| దీన్ని వేరే రోజుకి మార్చలేం. | It can't move to a later day. | `spare.cant` |
| ఇప్పుడే మొదలుపెట్టండి | Start now | `start_now` |
| ఇంకో {count} నిమిషాలు | {count} more minutes | `more_minutes` |
| Task-ని మార్చండి | Move the task | `move_task` |
| ఈ రోజు వద్దు | Not today | `not_today` |
| ఈ రోజుకి {what} చాలు | Enough {what} for today | `cover.title` |
| “{button}” రోజుకి రెండు సార్లు పనిచేస్తుంది. | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| జవాబు ఇవ్వండి | Reply | `talk.reply` |
| నేను వింటున్నాను | I'm listening | `talk.listening` |
| Microphone గరిష్ఠంగా {count} సెకన్లు on లో ఉంటుంది. Recording save అవ్వదు. | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| పంపండి | Send | `talk.send` |
| రద్దు చేయండి | Cancel | `talk.cancel` |
| ఆలోచిస్తున్నాను | Let me think | `talk.thinking` |
| మీరు: {text} | You: {text} | `talk.you` |
| జవాబు: {who} | Answer from {who} | `talk.by` |
| మాట్లాడండి | Talk | `talk.again` |
| మూసేయండి | Close | `talk.close` |
| Settings తెరవండి | Open Settings | `talk.settings` |
| ఇలాగే ఉండనివ్వండి | Leave it as it is | `talk.leave` |
| నాకు ఏమీ వినిపించలేదు. ఏమీ మారలేదు. | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| నాకు అర్థం కాలేదు. ఏమీ మారలేదు. | I didn't get that. Nothing was changed. | `talk.unclear` |
| మాట్లాడటానికి మీ Sarvam key కావాలి. Settings లో పెట్టవచ్చు. | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| ఇప్పుడు Sarvam అందుబాటులో లేదు. ఏమీ మారలేదు. | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| మీరు call లో ఉన్నారు, అందుకే నేను వినడం లేదు. | You're in a call, so I'm not listening. | `talk.call` |
| నేను microphone వాడలేకపోతున్నాను. Windows microphone settings చూడండి. | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| అది జరగలేదు, అందుకే ఏమీ మారలేదు. | That didn't work, so nothing was changed. | `talk.refused` |
| {task} మొదలుపెట్టండి | Start {task} | `talk.start_task` |
| {task} {length} తర్వాత మళ్ళీ | {task} again in {length} | `talk.snooze` |
| {task} ని {time} కి మార్చండి | Move {task} to {time} | `talk.move` |
| {task} ని ఇంకో రోజుకి మార్చండి | Move {task} to a later day | `talk.later` |
| {task} అయిపోయింది | {task} is done | `talk.done` |
| {task} తీసేయండి | Drop {task} | `talk.drop_task` |
| {task} చేర్చండి | Add {task} | `talk.add_task` |
| చదవడం మొదలుపెట్టండి | Start studying | `talk.start_study` |
| చదవడం ఆపండి | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} నిమిషం | {count} minute | `minutes_one` |
| {count} నిమిషాలు | {count} minutes | `minutes_many` |
| {count} గంట | {count} hour | `hours_one` |
| {count} గంటలు | {count} hours | `hours_many` |
| రేపు | tomorrow | `tomorrow` |
| నిన్న | yesterday | `yesterday` |
| సోమవారం | Mon | `mon` |
| మంగళవారం | Tue | `tue` |
| బుధవారం | Wed | `wed` |
| గురువారం | Thu | `thu` |
| శుక్రవారం | Fri | `fri` |
| శనివారం | Sat | `sat` |
| ఆదివారం | Sun | `sun` |

## Kannada

ಕನ್ನಡ, in `kn.json`. ADA's voice is `chaitra_kn_conversation`.

| ಕನ್ನಡ | English | Name |
|---|---|---|
| ನಾನು {robot}. {task} ನಿಮಗಾಗಿ wait ಮಾಡ್ತಿದೆ. | {robot} here. {task} is waiting. | `say.lock_task` |
| ನಾನು {robot}. Feed ಈಗ lock ಆಗಿದೆ. | {robot} here. The feed is locked. | `say.lock` |
| {task} time ಆಯ್ತು. | it's time for {task}. | `say.reminder` |
| Continue ಮಾಡೋಣವಾ? | Continue? | `say.continue` |
| ನಾನು {task}-ನ ಚಿಕ್ಕದು ಮಾಡಿದ್ದೀನಿ. | I made {task} shorter. | `say.shortened` |
| ನಾನು {task} drop ಮಾಡಿದೆ. | I dropped {task}. | `say.dropped` |
| ನೀವು {task}-ನ {position}-ನಲ್ಲಿ pause ಮಾಡಿದ್ರಿ. | You paused {task} at {position}. | `paused.task_at` |
| ನೀವು {task}-ನ pause ಮಾಡಿದ್ರಿ. | You paused {task}. | `paused.task` |
| ನೀವು ನಿಮ್ಮ study video-ನ {position}-ನಲ್ಲಿ pause ಮಾಡಿದ್ರಿ. | You paused your study video at {position}. | `paused.video_at` |
| ನೀವು ನಿಮ್ಮ study video-ನ pause ಮಾಡಿದ್ರಿ. | You paused your study video. | `paused.video` |
| Feed lock ಆಗಿದೆ | Feed locked | `lock.title` |
| Shorts ಮತ್ತು Reels {time}-ಗೆ ಮತ್ತೆ open ಆಗುತ್ತವೆ. | Shorts and Reels open again at {time}. | `lock.until` |
| ನನ್ನ task-ಗೆ ವಾಪಸ್ | Back to my task | `lock.back` |
| ಈ tab close ಮಾಡಿ | Close this tab | `lock.close` |
| ಮುಂದೆ: {task} | Next: {task} | `next` |
| ಯಾವುದೇ task set ಇಲ್ಲ. ADA-ದ dashboard-ನಿಂದ ಒಂದನ್ನ add ಮಾಡಿ. | No task set. Add one from ADA's dashboard. | `no_task` |
| ನಾನು ADA | ADA here | `entry.title` |
| ನಿಮಗೆ {count} scroll ಉಳಿದಿದೆ. | You have {count} scroll left. | `entry.left_one` |
| ನಿಮಗೆ {count} scrolls ಉಳಿದಿವೆ. | You have {count} scrolls left. | `entry.left_many` |
| Task start ಮಾಡಿ | Start task | `start_task` |
| ನನಗೆ ಈ video ಬೇಕು | I need this video | `need_video` |
| ಇದು ಒಂದು distraction ತರ ಕಾಣ್ತಿದೆ | This looks like a distraction | `distraction.title` |
| ಇದು study-ಗೋಸ್ಕರ | This is for study | `for_study` |
| ಇದು study, ಆದ್ರೆ ಈ task-ಗೆ ಅಲ್ಲ | Study, but not for this task | `aside.title` |
| ಇದು ನನ್ನ task-ಗೆ help ಮಾಡುತ್ತೆ | It helps my task | `helps` |
| ಇದು study-ಗೋಸ್ಕರನಾ? | Is this for study? | `unsure.title` |
| ನಿಮ್ಮ answer-ನ ನಾನು remember ಮಾಡ್ಕೊಳ್ತೀನಿ. | I'll remember your answer. | `remember` |
| ಹೌದು, study-ಗೆ | Yes, study | `yes_study` |
| {app} ಯಾವುದಕ್ಕೆ? | What is {app} for? | `group.title` |
| ನಾನು ಒಮ್ಮೆ ಮಾತ್ರ ಕೇಳ್ತೀನಿ. | I'll ask only once. | `group.once` |
| ನೀವು ಅದನ್ನ dashboard ಮೇಲೆ change ಮಾಡಬಹುದು. | You can change it on the dashboard. | `group.change` |
| Continue ಮಾಡೋಕೆ ready ಇದ್ದೀರಾ? | Ready to continue? | `nudge.title` |
| Continue ಮಾಡಿ | Continue | `nudge.continue` |
| ಈಗ ಅಲ್ಲ | Not now | `not_now` |
| ಹೌದು | Yes | `yes` |
| ಇಲ್ಲ | No | `no` |
| ಸರಿ | OK | `ok` |
| Undo | Undo | `undo` |
| ಆಯ್ತು | Done | `done` |
| ಶುರು ಮಾಡಿ | Start | `start` |
| {task} time ಆಯ್ತು | Time for {task} | `reminder.title` |
| {start} ರಿಂದ {end} ವರೆಗೆ | {start} to {end} | `from_to` |
| {length} ಬಿಟ್ಟು | In {length} | `in_minutes` |
| {task} ಮತ್ತೆ ಮತ್ತೆ ಮುಂದಕ್ಕೆ ಹೋಗ್ತಿದೆ | {task} keeps moving | `decide.title` |
| ನಾನು ಇದನ್ನ 3 ಸಲ move ಮಾಡಿದ್ದೀನಿ. | I moved it 3 times already. | `decide.detail` |
| ಈಗ ಏನು ಮಾಡೋಣ? | What should happen now? | `decide.note` |
| ಈಗಲೇ ಮಾಡ್ತೀನಿ | Do it now | `decide.now` |
| ಚಿಕ್ಕದು ಮಾಡಿ | Make it smaller | `decide.smaller` |
| ಬಿಟ್ಟುಬಿಡಿ | Drop it | `decide.drop` |
| ನೀವು {task} finish ಮಾಡಿದ್ರಾ? | Did you finish {task}? | `finish.title` |
| ಕೆಲಸದ ಈ ಭಾಗ: {start} ರಿಂದ {end} ವರೆಗೆ | This part of the work: {start} to {end} | `finish.part` |
| Plan: {start} ರಿಂದ {end} ವರೆಗೆ | Planned for: {start} to {end} | `finish.planned` |
| ಕೆಲಸ ನಡೀತಿದೆ: ಇನ್ನೂ {length}. | Still working: {length} more. | `finish.more` |
| ಕೆಲಸ ನಡೀತಿದೆ | Still working | `finish.working` |
| ನಿಮ್ಮ ದಿನ ಬದಲಾಗಿದೆ | Your day changed | `notice.title` |
| {who} ಆರಿಸಿದ್ದು | Chosen by {who} | `notice.by` |
| {task} ಈಗ {time}-ಗೆ | {task} moved to {time} | `change.moved` |
| {task} ಈಗ {length} ಮಾತ್ರ | {task} shortened to {length} | `change.shortened` |
| {task} drop ಆಗಿದೆ | {task} dropped | `change.dropped` |
| {task} miss ಆಗಿದೆ | {task} missed | `change.missed` |
| {task}-ನ {length}-ಗೆ ಜಾಗ ಇಲ್ಲ | No room for {length} of {task} | `change.no_room` |
| {task}-ಗೆ ನಿಮ್ಮ ನಿರ್ಧಾರ ಬೇಕು | {task} needs your decision | `change.asking` |
| ಇನ್ನೂ {count} ಬದಲಾವಣೆ | {count} more change | `change.more_one` |
| ಇನ್ನೂ {count} ಬದಲಾವಣೆಗಳು | {count} more changes | `change.more_many` |
| {task} deadline ಮೊದಲು ಇದೆ | {task} is due first | `why.due_first` |
| ಇವತ್ತು ಜಾಗ ಇಲ್ಲ | no room left today | `why.other_day` |
| ಮುಂದಿನ free time | the next free time | `why.free` |
| {task}-ಗೆ ಜಾಗ ಮಾಡೋಕೆ | to make room for {task} | `why.room` |
| ದಿನ ಬದಲಾಯ್ತು | the day changed | `why.day` |
| ದಿನ ತುಂಬಾ full ಆಗಿದೆ | the day is too full | `why.full` |
| ಮುಂದಿನ ದಿನಗಳಲ್ಲಿ ಜಾಗ ಇಲ್ಲ | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| ನಿಲ್ಲಿಸಿ | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| ಒಂದು alarm miss ಆಗಿದೆ | You missed an alarm | `alarm.missed` |
| Laptop sleep-ನಲ್ಲಿತ್ತು, ಇಲ್ಲ ADA close ಆಗಿತ್ತು. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| ಅದು {length} ಬಡೀತು. | It rang for {length}. | `alarm.rang` |
| ಮರೀಬೇಡಿ | Don't forget | `goals.title` |
| ADA ತೆರೆಯಿರಿ | Open ADA | `goals.open` |
| ಈ ವಾರ | This week | `goals.week` |
| ಈ ತಿಂಗಳು | This month | `goals.month` |
| ನೆನಪಲ್ಲಿ ಇಟ್ಕೊಳ್ಳಿ | Keep in mind | `goals.mind` |
| ಮತ್ತು ಇನ್ನೂ {count} | and {count} more | `goals.more` |
| ನಿಮ್ಮ ವಾರ | Your week | `friends.title` |
| {name} ಇವತ್ತು {length} ಓದಿದ್ದಾರೆ. ಇನ್ನು {need} ನಿಮಿಷ ಓದಿದರೆ ನೀವೂ ಸಮ. | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| ಈ ವಾರ ಇಲ್ಲಿಯವರೆಗೆ: ಕಳೆದ ವಾರಕ್ಕಿಂತ {count} scroll ಕಡಿಮೆ. | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| ಈ ವಾರ ಇಲ್ಲಿಯವರೆಗೆ: ಕಳೆದ ವಾರಕ್ಕಿಂತ {length} ಹೆಚ್ಚು ಓದಿದ್ದೀರಿ. | So far this week: {length} more study than last week. | `friends.studied_more` |
| ಇವತ್ತು ಇನ್ನು {need} ನಿಮಿಷ ಓದಿದರೆ ನಿಮ್ಮ ಕಳೆದ ವಾರಕ್ಕೆ ಸಮ. | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| ಸತತ {count} ದಿನ. ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ. | {count} days in a row. Nice work. | `friends.streak` |
| ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ತೆರೆಯುತ್ತಿಲ್ಲ | The dashboard can't open | `trouble.title` |
| ಬೇರೊಂದು ಪ್ರೋಗ್ರಾಂ ಪೋರ್ಟ್ {port} ಬಳಸುತ್ತಿದೆ. | Another program uses port {port}. | `trouble.text` |
| Shorts ಮತ್ತು Reels ಮಿತಿ ಈಗಲೂ ಕೆಲಸ ಮಾಡುತ್ತಿದೆ. ಆ ಪ್ರೋಗ್ರಾಂ ಮುಚ್ಚಿ, ನಂತರ ADA ಮುಚ್ಚಿ ಮತ್ತೆ ಶುರು ಮಾಡಿ. | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| ನಿಮ್ಮ data ಹಾಳಾಗಿತ್ತು | Your data was damaged | `data.title` |
| ADA {day} ರ copy ಗೆ ಹಿಂತಿರುಗಿದೆ. | ADA went back to the copy from {day}. | `data.text` |
| ಯಾವುದೇ copy ಇರಲಿಲ್ಲ, ಆದ್ದರಿಂದ ADA ಖಾಲಿಯಾಗಿ ಶುರುವಾಗುತ್ತಿದೆ. | There was no copy, so ADA starts empty. | `data.none` |
| ಹಾಳಾದ file ಇನ್ನೂ ADA ದ folder ನಲ್ಲಿದೆ. | The damaged file is still in ADA's folder. | `data.kept` |
| ADA ಅನ್ನು ಮುಚ್ಚಿ ಮತ್ತೆ ತೆರೆಯಿರಿ, ಆಗ ಅದು ತನ್ನನ್ನು ತಾನೇ ಸರಿಪಡಿಸಿಕೊಳ್ಳುತ್ತದೆ. | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| ನಿಮ್ಮ disk ಬಹುತೇಕ ತುಂಬಿದೆ | Your disk is almost full | `disk.title` |
| ಸ್ವಲ್ಪ ಜಾಗ ಖಾಲಿ ಮಾಡಿ, ಇಲ್ಲದಿದ್ದರೆ ADA ಗೆ ನಿಮ್ಮ ಬದಲಾವಣೆಗಳನ್ನು save ಮಾಡಲು ಆಗುವುದಿಲ್ಲ. | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA ದ ಒಂದು ಭಾಗ ಪದೇ ಪದೇ ನಿಲ್ಲುತ್ತಿದೆ | A part of ADA keeps failing | `part.title` |
| Shorts lock ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ. | The Shorts lock isn't working. | `part.lock` |
| Timetable ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ. | The timetable isn't working. | `part.timetable` |
| Alarm ಗಳು ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ. | The alarms aren't working. | `part.alarms` |
| Guard ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ. | The Guard isn't working. | `part.guard` |
| ADA {length} ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸುತ್ತದೆ. ನೀವು ADA ಅನ್ನು ಮುಚ್ಚಿ ಮತ್ತೆ ತೆರೆಯಲೂಬಹುದು. | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| ಇಂದಿನ Sarvam limit ಮುಗಿದಿದೆ | Today's Sarvam limit is reached | `calls.title` |
| ಇಂದು {count} calls ಆಗಿವೆ. ನಾಳೆಯವರೆಗೆ ADA AI ಇಲ್ಲದೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ. | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| Settings ನಲ್ಲಿ limit ಬದಲಾಯಿಸಬಹುದು. | You can change the limit in Settings. | `calls.change` |
| {task} ಇನ್ನೂ ಬಾಕಿ ಇದೆ. | {task} is still left. | `say.left` |
| ಇವತ್ತು {what} {length} ಆಯ್ತು | {length} of {what} today | `limit.title` |
| ನಿಮ್ಮ limit {length}. | Your limit is {length}. | `limit.detail` |
| {task}-ಗಾಗಿ {time}-ಗೆ ನಿಲ್ಲಿಸಿ | Stop at {time} for {task} | `stop.title` |
| ಆಮೇಲೆ ಇದಕ್ಕೆ ಸಾಕಷ್ಟು time ಇರಲ್ಲ. | After that, there isn't enough free time for it. | `stop.detail` |
| {task}-ಗೆ ಇನ್ನು extra time ಇಲ್ಲ | No spare time left for {task} | `spare.title` |
| ಇದನ್ನ ಮುಂದೂಡಿದ್ರೆ: {changes} | If you move it: {changes} | `spare.move` |
| ಇದನ್ನ ಬೇರೆ ದಿನಕ್ಕೆ ಹಾಕೋಕೆ ಆಗಲ್ಲ. | It can't move to a later day. | `spare.cant` |
| ಈಗಲೇ ಶುರು ಮಾಡಿ | Start now | `start_now` |
| ಇನ್ನೂ {count} ನಿಮಿಷ | {count} more minutes | `more_minutes` |
| Task ಮುಂದೂಡಿ | Move the task | `move_task` |
| ಇವತ್ತು ಬೇಡ | Not today | `not_today` |
| ಇವತ್ತಿಗೆ {what} ಸಾಕು | Enough {what} for today | `cover.title` |
| “{button}” ದಿನಕ್ಕೆ ಎರಡು ಸಲ ಕೆಲಸ ಮಾಡುತ್ತೆ. | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| ಉತ್ತರಿಸಿ | Reply | `talk.reply` |
| ನಾನು ಕೇಳ್ತಿದ್ದೀನಿ | I'm listening | `talk.listening` |
| Microphone ಹೆಚ್ಚಂದ್ರೆ {count} second on ಇರುತ್ತೆ. Recording save ಆಗಲ್ಲ. | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| ಕಳಿಸಿ | Send | `talk.send` |
| ರದ್ದು ಮಾಡಿ | Cancel | `talk.cancel` |
| ಯೋಚಿಸ್ತಿದ್ದೀನಿ | Let me think | `talk.thinking` |
| ನೀವು: {text} | You: {text} | `talk.you` |
| ಉತ್ತರ: {who} | Answer from {who} | `talk.by` |
| ಮಾತಾಡಿ | Talk | `talk.again` |
| ಮುಚ್ಚಿ | Close | `talk.close` |
| Settings ತೆರೆಯಿರಿ | Open Settings | `talk.settings` |
| ಹೀಗೇ ಇರಲಿ | Leave it as it is | `talk.leave` |
| ನನಗೆ ಏನೂ ಕೇಳಿಸಲಿಲ್ಲ. ಏನೂ ಬದಲಾಗಿಲ್ಲ. | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| ನನಗೆ ಅರ್ಥ ಆಗಲಿಲ್ಲ. ಏನೂ ಬದಲಾಗಿಲ್ಲ. | I didn't get that. Nothing was changed. | `talk.unclear` |
| ಮಾತಾಡೋಕೆ ನಿಮ್ಮ Sarvam key ಬೇಕು. Settings ನಲ್ಲಿ ಹಾಕಬಹುದು. | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| ಈಗ Sarvam ಸಿಗ್ತಿಲ್ಲ. ಏನೂ ಬದಲಾಗಿಲ್ಲ. | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| ನೀವು call ನಲ್ಲಿದ್ದೀರಿ, ಅದಕ್ಕೆ ನಾನು ಕೇಳ್ತಿಲ್ಲ. | You're in a call, so I'm not listening. | `talk.call` |
| ನನಗೆ microphone ಬಳಸೋಕೆ ಆಗ್ತಿಲ್ಲ. Windows microphone settings ನೋಡಿ. | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| ಅದು ಆಗಲಿಲ್ಲ, ಅದಕ್ಕೆ ಏನೂ ಬದಲಾಗಿಲ್ಲ. | That didn't work, so nothing was changed. | `talk.refused` |
| {task} ಶುರು ಮಾಡಿ | Start {task} | `talk.start_task` |
| {task} {length} ಆದ್ಮೇಲೆ ಮತ್ತೆ | {task} again in {length} | `talk.snooze` |
| {task} ಅನ್ನು {time} ಗೆ ಹಾಕಿ | Move {task} to {time} | `talk.move` |
| {task} ಅನ್ನು ಬೇರೆ ದಿನಕ್ಕೆ ಹಾಕಿ | Move {task} to a later day | `talk.later` |
| {task} ಮುಗೀತು | {task} is done | `talk.done` |
| {task} ತೆಗೆದುಹಾಕಿ | Drop {task} | `talk.drop_task` |
| {task} ಸೇರಿಸಿ | Add {task} | `talk.add_task` |
| ಓದೋಕೆ ಶುರು ಮಾಡಿ | Start studying | `talk.start_study` |
| ಓದು ನಿಲ್ಲಿಸಿ | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} ನಿಮಿಷ | {count} minute | `minutes_one` |
| {count} ನಿಮಿಷ | {count} minutes | `minutes_many` |
| {count} ಗಂಟೆ | {count} hour | `hours_one` |
| {count} ಗಂಟೆ | {count} hours | `hours_many` |
| ನಾಳೆ | tomorrow | `tomorrow` |
| ನಿನ್ನೆ | yesterday | `yesterday` |
| ಸೋಮವಾರ | Mon | `mon` |
| ಮಂಗಳವಾರ | Tue | `tue` |
| ಬುಧವಾರ | Wed | `wed` |
| ಗುರುವಾರ | Thu | `thu` |
| ಶುಕ್ರವಾರ | Fri | `fri` |
| ಶನಿವಾರ | Sat | `sat` |
| ಭಾನುವಾರ | Sun | `sun` |

## Malayalam

മലയാളം, in `ml.json`. ADA's voice is `anagha_ml_companion`.

| മലയാളം | English | Name |
|---|---|---|
| ഞാൻ {robot}. {task} നിങ്ങളെ wait ചെയ്യുന്നു. | {robot} here. {task} is waiting. | `say.lock_task` |
| ഞാൻ {robot}. Feed ഇപ്പോൾ lock ആണ്. | {robot} here. The feed is locked. | `say.lock` |
| {task}-ന്റെ time ആയി. | it's time for {task}. | `say.reminder` |
| Continue ചെയ്യണോ? | Continue? | `say.continue` |
| ഞാൻ {task} ചെറുതാക്കി. | I made {task} shorter. | `say.shortened` |
| ഞാൻ {task} drop ചെയ്തു. | I dropped {task}. | `say.dropped` |
| നിങ്ങൾ {task} {position}-ൽ pause ചെയ്തു. | You paused {task} at {position}. | `paused.task_at` |
| നിങ്ങൾ {task} pause ചെയ്തു. | You paused {task}. | `paused.task` |
| നിങ്ങൾ study video {position}-ൽ pause ചെയ്തു. | You paused your study video at {position}. | `paused.video_at` |
| നിങ്ങൾ study video pause ചെയ്തു. | You paused your study video. | `paused.video` |
| Feed lock ആയി | Feed locked | `lock.title` |
| Shorts-ഉം Reels-ഉം {time}-ന് വീണ്ടും open ആകും. | Shorts and Reels open again at {time}. | `lock.until` |
| എന്റെ task-ലേക്ക് | Back to my task | `lock.back` |
| ഈ tab close ചെയ്യുക | Close this tab | `lock.close` |
| അടുത്തത്: {task} | Next: {task} | `next` |
| Task ഒന്നും set ചെയ്തിട്ടില്ല. ADA-യുടെ dashboard-ൽ നിന്ന് ഒരെണ്ണം add ചെയ്യൂ. | No task set. Add one from ADA's dashboard. | `no_task` |
| ഞാൻ ADA | ADA here | `entry.title` |
| നിങ്ങൾക്ക് {count} scroll ബാക്കിയുണ്ട്. | You have {count} scroll left. | `entry.left_one` |
| നിങ്ങൾക്ക് {count} scrolls ബാക്കിയുണ്ട്. | You have {count} scrolls left. | `entry.left_many` |
| Task start ചെയ്യുക | Start task | `start_task` |
| എനിക്ക് ഈ video വേണം | I need this video | `need_video` |
| ഇതൊരു distraction ആയിട്ട് തോന്നുന്നല്ലോ | This looks like a distraction | `distraction.title` |
| ഇത് study-ക്ക് വേണ്ടിയാണ് | This is for study | `for_study` |
| ഇത് study ആണ്, പക്ഷേ ഈ task-ന് അല്ല | Study, but not for this task | `aside.title` |
| എന്റെ task-നെ ഇത് help ചെയ്യും | It helps my task | `helps` |
| ഇത് study-ക്ക് ആണോ? | Is this for study? | `unsure.title` |
| നിങ്ങളുടെ answer ഞാൻ ഓർത്തു വയ്ക്കാം. | I'll remember your answer. | `remember` |
| അതെ, study-ക്ക് | Yes, study | `yes_study` |
| {app} എന്തിനാണ്? | What is {app} for? | `group.title` |
| ഞാൻ ഒരിക്കൽ മാത്രമേ ചോദിക്കുള്ളൂ. | I'll ask only once. | `group.once` |
| Dashboard-ൽ നിങ്ങൾക്ക് അത് change ചെയ്യാം. | You can change it on the dashboard. | `group.change` |
| Continue ചെയ്യാൻ ready ആണോ? | Ready to continue? | `nudge.title` |
| Continue ചെയ്യൂ | Continue | `nudge.continue` |
| ഇപ്പോൾ അല്ല | Not now | `not_now` |
| അതെ | Yes | `yes` |
| ഇല്ല | No | `no` |
| ശരി | OK | `ok` |
| Undo | Undo | `undo` |
| കഴിഞ്ഞു | Done | `done` |
| തുടങ്ങാം | Start | `start` |
| {task}-ന്റെ time ആയി | Time for {task} | `reminder.title` |
| {start} മുതൽ {end} വരെ | {start} to {end} | `from_to` |
| {length} കഴിഞ്ഞ് | In {length} | `in_minutes` |
| {task} വീണ്ടും വീണ്ടും മാറിപ്പോകുന്നു | {task} keeps moving | `decide.title` |
| ഞാൻ ഇത് 3 തവണ move ചെയ്തു. | I moved it 3 times already. | `decide.detail` |
| ഇനി എന്ത് ചെയ്യണം? | What should happen now? | `decide.note` |
| ഇപ്പോൾ ചെയ്യാം | Do it now | `decide.now` |
| ചെറുതാക്കുക | Make it smaller | `decide.smaller` |
| ഉപേക്ഷിക്കുക | Drop it | `decide.drop` |
| നിങ്ങൾ {task} finish ചെയ്തോ? | Did you finish {task}? | `finish.title` |
| ജോലിയുടെ ഈ ഭാഗം: {start} മുതൽ {end} വരെ | This part of the work: {start} to {end} | `finish.part` |
| Plan: {start} മുതൽ {end} വരെ | Planned for: {start} to {end} | `finish.planned` |
| ജോലി നടക്കുന്നു: {length} കൂടി. | Still working: {length} more. | `finish.more` |
| ജോലി നടക്കുന്നു | Still working | `finish.working` |
| നിങ്ങളുടെ ദിവസം മാറി | Your day changed | `notice.title` |
| {who} തിരഞ്ഞെടുത്തത് | Chosen by {who} | `notice.by` |
| {task} ഇപ്പോൾ {time}-ന് | {task} moved to {time} | `change.moved` |
| {task} ഇപ്പോൾ {length} മാത്രം | {task} shortened to {length} | `change.shortened` |
| {task} drop ആയി | {task} dropped | `change.dropped` |
| {task} miss ആയി | {task} missed | `change.missed` |
| {task}-ന്റെ {length}-ന് സ്ഥലമില്ല | No room for {length} of {task} | `change.no_room` |
| {task}-ന് നിങ്ങളുടെ തീരുമാനം വേണം | {task} needs your decision | `change.asking` |
| {count} മാറ്റം കൂടി | {count} more change | `change.more_one` |
| {count} മാറ്റങ്ങൾ കൂടി | {count} more changes | `change.more_many` |
| {task}-ന്റെ deadline ആദ്യമാണ് | {task} is due first | `why.due_first` |
| ഇന്ന് സ്ഥലമില്ല | no room left today | `why.other_day` |
| അടുത്ത free time | the next free time | `why.free` |
| {task}-ന് സ്ഥലമുണ്ടാക്കാൻ | to make room for {task} | `why.room` |
| ദിവസം മാറി | the day changed | `why.day` |
| ദിവസം നിറഞ്ഞിരിക്കുന്നു | the day is too full | `why.full` |
| അടുത്ത ദിവസങ്ങളിൽ സ്ഥലമില്ല | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| നിർത്തൂ | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| ഒരു alarm miss ആയി | You missed an alarm | `alarm.missed` |
| Laptop sleep-ൽ ആയിരുന്നു, അല്ലെങ്കിൽ ADA close ആയിരുന്നു. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| അത് {length} മുഴങ്ങി. | It rang for {length}. | `alarm.rang` |
| മറക്കണ്ട | Don't forget | `goals.title` |
| ADA തുറക്കുക | Open ADA | `goals.open` |
| ഈ ആഴ്ച | This week | `goals.week` |
| ഈ മാസം | This month | `goals.month` |
| ഓർക്കുക | Keep in mind | `goals.mind` |
| പിന്നെ {count} കൂടി | and {count} more | `goals.more` |
| നിങ്ങളുടെ ആഴ്ച | Your week | `friends.title` |
| {name} ഇന്ന് {length} പഠിച്ചു. ഇനി {need} മിനിറ്റ് കൂടി പഠിച്ചാൽ നിങ്ങളും ഒപ്പമെത്തും. | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| ഈ ആഴ്ച ഇതുവരെ: കഴിഞ്ഞ ആഴ്ചയേക്കാൾ {count} scroll കുറവ്. | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| ഈ ആഴ്ച ഇതുവരെ: കഴിഞ്ഞ ആഴ്ചയേക്കാൾ {length} കൂടുതൽ പഠിച്ചു. | So far this week: {length} more study than last week. | `friends.studied_more` |
| ഇന്ന് {need} മിനിറ്റ് കൂടി പഠിച്ചാൽ നിങ്ങളുടെ കഴിഞ്ഞ ആഴ്ചയ്ക്കൊപ്പമെത്തും. | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| തുടർച്ചയായി {count} ദിവസം. വളരെ നന്നായി. | {count} days in a row. Nice work. | `friends.streak` |
| ഡാഷ്‌ബോർഡ് തുറക്കുന്നില്ല | The dashboard can't open | `trouble.title` |
| മറ്റൊരു പ്രോഗ്രാം പോർട്ട് {port} ഉപയോഗിക്കുന്നു. | Another program uses port {port}. | `trouble.text` |
| Shorts, Reels പരിധി ഇപ്പോഴും പ്രവർത്തിക്കുന്നുണ്ട്. ആ പ്രോഗ്രാം അടയ്ക്കുക, എന്നിട്ട് ADA അടച്ച് വീണ്ടും തുടങ്ങുക. | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| നിങ്ങളുടെ data കേടായിരുന്നു | Your data was damaged | `data.title` |
| ADA {day}-ലെ copy-യിലേക്ക് മടങ്ങി. | ADA went back to the copy from {day}. | `data.text` |
| ഒരു copy-യും ഇല്ലായിരുന്നു, അതിനാൽ ADA ശൂന്യമായി തുടങ്ങുന്നു. | There was no copy, so ADA starts empty. | `data.none` |
| കേടായ file ഇപ്പോഴും ADA-യുടെ folder-ൽ ഉണ്ട്. | The damaged file is still in ADA's folder. | `data.kept` |
| ADA അടച്ച് വീണ്ടും തുറക്കൂ, അപ്പോൾ അത് സ്വയം ശരിയാക്കും. | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| നിങ്ങളുടെ disk ഏകദേശം നിറഞ്ഞു | Your disk is almost full | `disk.title` |
| കുറച്ച് സ്ഥലം ഒഴിവാക്കൂ, അല്ലെങ്കിൽ ADA-യ്ക്ക് നിങ്ങളുടെ മാറ്റങ്ങൾ save ചെയ്യാൻ കഴിയില്ല. | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA-യുടെ ഒരു ഭാഗം വീണ്ടും വീണ്ടും നിന്നുപോകുന്നു | A part of ADA keeps failing | `part.title` |
| Shorts lock പ്രവർത്തിക്കുന്നില്ല. | The Shorts lock isn't working. | `part.lock` |
| Timetable പ്രവർത്തിക്കുന്നില്ല. | The timetable isn't working. | `part.timetable` |
| Alarm പ്രവർത്തിക്കുന്നില്ല. | The alarms aren't working. | `part.alarms` |
| Guard പ്രവർത്തിക്കുന്നില്ല. | The Guard isn't working. | `part.guard` |
| ADA {length} കഴിഞ്ഞ് വീണ്ടും ശ്രമിക്കും. നിങ്ങൾക്ക് ADA അടച്ച് വീണ്ടും തുറക്കുകയും ചെയ്യാം. | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| ഇന്നത്തെ Sarvam limit കഴിഞ്ഞു | Today's Sarvam limit is reached | `calls.title` |
| ഇന്ന് {count} calls ആയി. നാളെ വരെ ADA AI ഇല്ലാതെ പ്രവർത്തിക്കും. | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| Settings-ൽ limit മാറ്റാം. | You can change the limit in Settings. | `calls.change` |
| {task} ഇനിയും ബാക്കിയുണ്ട്. | {task} is still left. | `say.left` |
| ഇന്ന് {what} {length} ആയി | {length} of {what} today | `limit.title` |
| നിങ്ങളുടെ limit {length} ആണ്. | Your limit is {length}. | `limit.detail` |
| {task}-ന് വേണ്ടി {time}-ന് നിർത്തൂ | Stop at {time} for {task} | `stop.title` |
| അതിനുശേഷം ഇതിന് മതിയായ സമയം ഉണ്ടാവില്ല. | After that, there isn't enough free time for it. | `stop.detail` |
| {task}-ന് ഇനി extra സമയമില്ല | No spare time left for {task} | `spare.title` |
| ഇത് മാറ്റിയാൽ: {changes} | If you move it: {changes} | `spare.move` |
| ഇത് മറ്റൊരു ദിവസത്തേക്ക് മാറ്റാൻ പറ്റില്ല. | It can't move to a later day. | `spare.cant` |
| ഇപ്പോൾ തുടങ്ങൂ | Start now | `start_now` |
| {count} മിനിറ്റ് കൂടി | {count} more minutes | `more_minutes` |
| Task മാറ്റിവെക്കൂ | Move the task | `move_task` |
| ഇന്ന് വേണ്ട | Not today | `not_today` |
| ഇന്നത്തേക്ക് {what} മതി | Enough {what} for today | `cover.title` |
| “{button}” ദിവസം രണ്ടു തവണ ഉപയോഗിക്കാം. | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| മറുപടി പറയൂ | Reply | `talk.reply` |
| ഞാൻ കേൾക്കുന്നുണ്ട് | I'm listening | `talk.listening` |
| Microphone പരമാവധി {count} second on ആയിരിക്കും. Recording save ചെയ്യില്ല. | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| അയയ്ക്കൂ | Send | `talk.send` |
| റദ്ദാക്കൂ | Cancel | `talk.cancel` |
| ആലോചിക്കട്ടെ | Let me think | `talk.thinking` |
| നിങ്ങൾ: {text} | You: {text} | `talk.you` |
| മറുപടി: {who} | Answer from {who} | `talk.by` |
| സംസാരിക്കൂ | Talk | `talk.again` |
| അടയ്ക്കൂ | Close | `talk.close` |
| Settings തുറക്കൂ | Open Settings | `talk.settings` |
| ഇങ്ങനെ തന്നെ മതി | Leave it as it is | `talk.leave` |
| ഞാൻ ഒന്നും കേട്ടില്ല. ഒന്നും മാറിയില്ല. | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| എനിക്ക് മനസ്സിലായില്ല. ഒന്നും മാറിയില്ല. | I didn't get that. Nothing was changed. | `talk.unclear` |
| സംസാരിക്കാൻ നിങ്ങളുടെ Sarvam key വേണം. Settings-ൽ ചേർക്കാം. | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| ഇപ്പോൾ Sarvam കിട്ടുന്നില്ല. ഒന്നും മാറിയില്ല. | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| നിങ്ങൾ call-ലാണ്, അതുകൊണ്ട് ഞാൻ കേൾക്കുന്നില്ല. | You're in a call, so I'm not listening. | `talk.call` |
| എനിക്ക് microphone ഉപയോഗിക്കാൻ പറ്റുന്നില്ല. Windows microphone settings നോക്കൂ. | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| അത് നടന്നില്ല, അതുകൊണ്ട് ഒന്നും മാറിയില്ല. | That didn't work, so nothing was changed. | `talk.refused` |
| {task} തുടങ്ങൂ | Start {task} | `talk.start_task` |
| {task} {length} കഴിഞ്ഞ് വീണ്ടും | {task} again in {length} | `talk.snooze` |
| {task} {time}-ലേക്ക് മാറ്റൂ | Move {task} to {time} | `talk.move` |
| {task} വേറൊരു ദിവസത്തേക്ക് മാറ്റൂ | Move {task} to a later day | `talk.later` |
| {task} കഴിഞ്ഞു | {task} is done | `talk.done` |
| {task} ഒഴിവാക്കൂ | Drop {task} | `talk.drop_task` |
| {task} ചേർക്കൂ | Add {task} | `talk.add_task` |
| പഠനം തുടങ്ങൂ | Start studying | `talk.start_study` |
| പഠനം നിർത്തൂ | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} മിനിറ്റ് | {count} minute | `minutes_one` |
| {count} മിനിറ്റ് | {count} minutes | `minutes_many` |
| {count} മണിക്കൂർ | {count} hour | `hours_one` |
| {count} മണിക്കൂർ | {count} hours | `hours_many` |
| നാളെ | tomorrow | `tomorrow` |
| ഇന്നലെ | yesterday | `yesterday` |
| തിങ്കളാഴ്ച | Mon | `mon` |
| ചൊവ്വാഴ്ച | Tue | `tue` |
| ബുധനാഴ്ച | Wed | `wed` |
| വ്യാഴാഴ്ച | Thu | `thu` |
| വെള്ളിയാഴ്ച | Fri | `fri` |
| ശനിയാഴ്ച | Sat | `sat` |
| ഞായറാഴ്ച | Sun | `sun` |

## Marathi

मराठी, in `mr.json`. ADA's voice is `ishita_mr_conversational`.

| मराठी | English | Name |
|---|---|---|
| मी {robot}. {task} तुमची वाट पाहत आहे. | {robot} here. {task} is waiting. | `say.lock_task` |
| मी {robot}. Feed आता lock आहे. | {robot} here. The feed is locked. | `say.lock` |
| {task}-ची वेळ झाली. | it's time for {task}. | `say.reminder` |
| Continue करायचे का? | Continue? | `say.continue` |
| मी {task} छोटे केले. | I made {task} shorter. | `say.shortened` |
| मी {task} drop केला. | I dropped {task}. | `say.dropped` |
| तुम्ही {task} {position}-वर pause केले होते. | You paused {task} at {position}. | `paused.task_at` |
| तुम्ही {task} pause केले होते. | You paused {task}. | `paused.task` |
| तुम्ही तुमचा study video {position}-वर pause केला होता. | You paused your study video at {position}. | `paused.video_at` |
| तुम्ही तुमचा study video pause केला होता. | You paused your study video. | `paused.video` |
| Feed lock झाली | Feed locked | `lock.title` |
| Shorts आणि Reels {time} वाजता पुन्हा उघडतील. | Shorts and Reels open again at {time}. | `lock.until` |
| माझ्या task-कडे परत | Back to my task | `lock.back` |
| ही tab close करा | Close this tab | `lock.close` |
| पुढे: {task} | Next: {task} | `next` |
| काहीही task set नाही. ADA-च्या dashboard-वरून एक add करा. | No task set. Add one from ADA's dashboard. | `no_task` |
| मी ADA | ADA here | `entry.title` |
| तुमच्याकडे {count} scroll शिल्लक आहे. | You have {count} scroll left. | `entry.left_one` |
| तुमच्याकडे {count} scrolls शिल्लक आहेत. | You have {count} scrolls left. | `entry.left_many` |
| Task start करा | Start task | `start_task` |
| मला हा video हवा आहे | I need this video | `need_video` |
| हे एक distraction वाटतंय | This looks like a distraction | `distraction.title` |
| हे study-साठी आहे | This is for study | `for_study` |
| हा study आहे, पण या task-साठी नाही | Study, but not for this task | `aside.title` |
| हे माझ्या task-ला मदत करते | It helps my task | `helps` |
| हे study-साठी आहे का? | Is this for study? | `unsure.title` |
| मी तुमचा answer remember करेन. | I'll remember your answer. | `remember` |
| हो, study-साठी | Yes, study | `yes_study` |
| {app} कशासाठी आहे? | What is {app} for? | `group.title` |
| मी फक्त एकदाच विचारते. | I'll ask only once. | `group.once` |
| तुम्ही ते dashboard-वर change करू शकता. | You can change it on the dashboard. | `group.change` |
| Continue करायला ready आहात का? | Ready to continue? | `nudge.title` |
| Continue करा | Continue | `nudge.continue` |
| आत्ता नाही | Not now | `not_now` |
| हो | Yes | `yes` |
| नाही | No | `no` |
| ठीक आहे | OK | `ok` |
| Undo | Undo | `undo` |
| झाले | Done | `done` |
| सुरू करा | Start | `start` |
| {task}-ची वेळ झाली | Time for {task} | `reminder.title` |
| {start} ते {end} | {start} to {end} | `from_to` |
| {length} नंतर | In {length} | `in_minutes` |
| {task} पुन्हा पुन्हा पुढे ढकलले जात आहे | {task} keeps moving | `decide.title` |
| मी हे 3 वेळा move केले आहे. | I moved it 3 times already. | `decide.detail` |
| आता काय करायचे? | What should happen now? | `decide.note` |
| आत्ताच करू | Do it now | `decide.now` |
| छोटे करा | Make it smaller | `decide.smaller` |
| सोडून द्या | Drop it | `decide.drop` |
| तुम्ही {task} complete केला का? | Did you finish {task}? | `finish.title` |
| कामाचा हा भाग: {start} ते {end} | This part of the work: {start} to {end} | `finish.part` |
| Plan होता: {start} ते {end} | Planned for: {start} to {end} | `finish.planned` |
| काम चालू आहे: आणखी {length}. | Still working: {length} more. | `finish.more` |
| काम चालू आहे | Still working | `finish.working` |
| तुमचा दिवस बदलला | Your day changed | `notice.title` |
| {who}-ने निवडले | Chosen by {who} | `notice.by` |
| {task} आता {time} वाजता आहे | {task} moved to {time} | `change.moved` |
| {task} आता {length} चे आहे | {task} shortened to {length} | `change.shortened` |
| {task} drop झाला | {task} dropped | `change.dropped` |
| {task} miss झाला | {task} missed | `change.missed` |
| {task}-च्या {length} साठी जागा नाही | No room for {length} of {task} | `change.no_room` |
| {task}-साठी तुमचा निर्णय हवा | {task} needs your decision | `change.asking` |
| आणखी {count} बदल | {count} more change | `change.more_one` |
| आणखी {count} बदल | {count} more changes | `change.more_many` |
| {task}-ची deadline आधी आहे | {task} is due first | `why.due_first` |
| आज जागा उरली नाही | no room left today | `why.other_day` |
| पुढचा मोकळा वेळ | the next free time | `why.free` |
| {task}-साठी जागा करण्यासाठी | to make room for {task} | `why.room` |
| दिवस बदलला | the day changed | `why.day` |
| दिवस खूप भरलेला आहे | the day is too full | `why.full` |
| पुढच्या दिवसांत जागा नाही | no room in the next days | `why.none` |
| अलार्म | Alarm | `alarm` |
| बंद करा | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| तुमचा alarm चुकला | You missed an alarm | `alarm.missed` |
| Laptop sleep-मध्ये होता, किंवा ADA बंद होती. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| तो {length} वाजला. | It rang for {length}. | `alarm.rang` |
| विसरू नका | Don't forget | `goals.title` |
| ADA उघडा | Open ADA | `goals.open` |
| या आठवड्यात | This week | `goals.week` |
| या महिन्यात | This month | `goals.month` |
| लक्षात ठेवा | Keep in mind | `goals.mind` |
| आणि आणखी {count} | and {count} more | `goals.more` |
| तुमचा आठवडा | Your week | `friends.title` |
| आज {name} यांचा {length} अभ्यास झाला. आणखी {need} मिनिटे, आणि तुम्ही बरोबरीत. | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| या आठवड्यात आतापर्यंत: मागच्या आठवड्यापेक्षा {count} scroll कमी. | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| या आठवड्यात आतापर्यंत: मागच्या आठवड्यापेक्षा {length} जास्त अभ्यास. | So far this week: {length} more study than last week. | `friends.studied_more` |
| आज आणखी {need} मिनिटे, आणि तुम्ही तुमच्या मागच्या आठवड्याच्या बरोबरीत. | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| सलग {count} दिवस. खूप छान. | {count} days in a row. Nice work. | `friends.streak` |
| डॅशबोर्ड उघडत नाही | The dashboard can't open | `trouble.title` |
| दुसरा एक प्रोग्राम पोर्ट {port} वापरत आहे. | Another program uses port {port}. | `trouble.text` |
| Shorts आणि Reels ची मर्यादा अजूनही काम करते. तो प्रोग्राम बंद करा, मग ADA बंद करून पुन्हा सुरू करा. | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| तुमचा data खराब झाला होता | Your data was damaged | `data.title` |
| ADA ने {day} ची copy परत आणली आहे. | ADA went back to the copy from {day}. | `data.text` |
| कोणतीही copy नव्हती, म्हणून ADA रिकामी सुरू होत आहे. | There was no copy, so ADA starts empty. | `data.none` |
| खराब file अजूनही ADA च्या folder मध्ये आहे. | The damaged file is still in ADA's folder. | `data.kept` |
| ADA बंद करून पुन्हा उघडा, म्हणजे ती स्वतःला दुरुस्त करेल. | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| तुमची disk जवळजवळ भरली आहे | Your disk is almost full | `disk.title` |
| थोडी जागा मोकळी करा, नाहीतर ADA ला तुमचे बदल save करता येणार नाहीत. | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA चा एक भाग सारखा थांबत आहे | A part of ADA keeps failing | `part.title` |
| Shorts lock काम करत नाही. | The Shorts lock isn't working. | `part.lock` |
| Timetable काम करत नाही. | The timetable isn't working. | `part.timetable` |
| Alarm काम करत नाहीत. | The alarms aren't working. | `part.alarms` |
| Guard काम करत नाही. | The Guard isn't working. | `part.guard` |
| ADA {length} नंतर पुन्हा प्रयत्न करेल. तुम्ही ADA बंद करून पुन्हा उघडूही शकता. | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| आजची Sarvam limit संपली | Today's Sarvam limit is reached | `calls.title` |
| आज {count} calls झाले. ADA उद्यापर्यंत AI शिवाय काम करेल. | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| तुम्ही Settings मध्ये limit बदलू शकता. | You can change the limit in Settings. | `calls.change` |
| {task} अजून बाकी आहे. | {task} is still left. | `say.left` |
| आज {what} {length} झाले | {length} of {what} today | `limit.title` |
| तुमची limit {length} आहे. | Your limit is {length}. | `limit.detail` |
| {task}-साठी {time} वाजता थांबा | Stop at {time} for {task} | `stop.title` |
| त्यानंतर यासाठी पुरेसा वेळ उरणार नाही. | After that, there isn't enough free time for it. | `stop.detail` |
| {task}-साठी आता extra वेळ उरला नाही | No spare time left for {task} | `spare.title` |
| हे पुढे ढकलल्यास: {changes} | If you move it: {changes} | `spare.move` |
| हे दुसऱ्या दिवशी नेता येणार नाही. | It can't move to a later day. | `spare.cant` |
| आत्ता सुरू करा | Start now | `start_now` |
| आणखी {count} मिनिटे | {count} more minutes | `more_minutes` |
| Task पुढे ढकला | Move the task | `move_task` |
| आज नको | Not today | `not_today` |
| आजसाठी {what} पुरे | Enough {what} for today | `cover.title` |
| “{button}” दिवसातून दोनदा चालते. | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| उत्तर द्या | Reply | `talk.reply` |
| मी ऐकतेय | I'm listening | `talk.listening` |
| Microphone जास्तीत जास्त {count} second चालू असतो. Recording save होत नाही. | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| पाठवा | Send | `talk.send` |
| रद्द करा | Cancel | `talk.cancel` |
| विचार करते | Let me think | `talk.thinking` |
| तुम्ही: {text} | You: {text} | `talk.you` |
| उत्तर: {who} | Answer from {who} | `talk.by` |
| बोला | Talk | `talk.again` |
| बंद करा | Close | `talk.close` |
| Settings उघडा | Open Settings | `talk.settings` |
| आहे तसंच राहू द्या | Leave it as it is | `talk.leave` |
| मला काही ऐकू आलं नाही. काही बदललं नाही. | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| मला कळलं नाही. काही बदललं नाही. | I didn't get that. Nothing was changed. | `talk.unclear` |
| बोलण्यासाठी मला तुमची Sarvam key हवी. ती Settings मध्ये टाकू शकता. | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| आत्ता Sarvam पर्यंत पोहोचता येत नाही. काही बदललं नाही. | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| तुम्ही call वर आहात, म्हणून मी ऐकत नाही. | You're in a call, so I'm not listening. | `talk.call` |
| मला microphone वापरता येत नाही. Windows च्या microphone settings बघा. | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| ते झालं नाही, म्हणून काही बदललं नाही. | That didn't work, so nothing was changed. | `talk.refused` |
| {task} सुरू करा | Start {task} | `talk.start_task` |
| {task} {length} नंतर पुन्हा | {task} again in {length} | `talk.snooze` |
| {task} {time} ला करा | Move {task} to {time} | `talk.move` |
| {task} नंतरच्या दिवशी करा | Move {task} to a later day | `talk.later` |
| {task} झालं | {task} is done | `talk.done` |
| {task} काढून टाका | Drop {task} | `talk.drop_task` |
| {task} जोडा | Add {task} | `talk.add_task` |
| अभ्यास सुरू करा | Start studying | `talk.start_study` |
| अभ्यास थांबवा | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} मिनिट | {count} minute | `minutes_one` |
| {count} मिनिटे | {count} minutes | `minutes_many` |
| {count} तास | {count} hour | `hours_one` |
| {count} तास | {count} hours | `hours_many` |
| उद्या | tomorrow | `tomorrow` |
| काल | yesterday | `yesterday` |
| सोमवार | Mon | `mon` |
| मंगळवार | Tue | `tue` |
| बुधवार | Wed | `wed` |
| गुरुवार | Thu | `thu` |
| शुक्रवार | Fri | `fri` |
| शनिवार | Sat | `sat` |
| रविवार | Sun | `sun` |

**When ADA has a man's voice,** these are different:

| मराठी | English | Name |
|---|---|---|
| मी फक्त एकदाच विचारतो. | I'll ask only once. | `group.once` |
| Laptop sleep-मध्ये होता, किंवा ADA बंद होता. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| कोणतीही copy नव्हती, म्हणून ADA रिकामा सुरू होत आहे. | There was no copy, so ADA starts empty. | `data.none` |
| ADA बंद करून पुन्हा उघडा, म्हणजे तो स्वतःला दुरुस्त करेल. | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| मी ऐकतोय | I'm listening | `talk.listening` |
| विचार करतो | Let me think | `talk.thinking` |

## Gujarati

ગુજરાતી, in `gu.json`. ADA's voice is `pooja_gu_conversational`.

| ગુજરાતી | English | Name |
|---|---|---|
| હું {robot}. {task} તમારી રાહ જુએ છે. | {robot} here. {task} is waiting. | `say.lock_task` |
| હું {robot}. Feed અત્યારે lock છે. | {robot} here. The feed is locked. | `say.lock` |
| {task}-નો time થઈ ગયો. | it's time for {task}. | `say.reminder` |
| Continue કરીએ? | Continue? | `say.continue` |
| મેં {task} નાનું કરી દીધું. | I made {task} shorter. | `say.shortened` |
| મેં {task} drop કરી દીધો. | I dropped {task}. | `say.dropped` |
| તમે {task} {position} પર pause કર્યું હતું. | You paused {task} at {position}. | `paused.task_at` |
| તમે {task} pause કર્યું હતું. | You paused {task}. | `paused.task` |
| તમે તમારો study video {position} પર pause કર્યો હતો. | You paused your study video at {position}. | `paused.video_at` |
| તમે તમારો study video pause કર્યો હતો. | You paused your study video. | `paused.video` |
| Feed lock થઈ ગઈ | Feed locked | `lock.title` |
| Shorts અને Reels {time} વાગ્યે ફરી ખૂલશે. | Shorts and Reels open again at {time}. | `lock.until` |
| મારા task પર પાછા | Back to my task | `lock.back` |
| આ tab close કરો | Close this tab | `lock.close` |
| હવે પછી: {task} | Next: {task} | `next` |
| કોઈ task set નથી. ADA-ના dashboard-માંથી એક add કરો. | No task set. Add one from ADA's dashboard. | `no_task` |
| હું ADA | ADA here | `entry.title` |
| તમારી પાસે {count} scroll બાકી છે. | You have {count} scroll left. | `entry.left_one` |
| તમારી પાસે {count} scrolls બાકી છે. | You have {count} scrolls left. | `entry.left_many` |
| Task start કરો | Start task | `start_task` |
| મને આ video જોઈએ છે | I need this video | `need_video` |
| આ તો distraction જેવું લાગે છે | This looks like a distraction | `distraction.title` |
| આ study માટે છે | This is for study | `for_study` |
| આ study છે, પણ આ task માટે નથી | Study, but not for this task | `aside.title` |
| એ મારા task-માં help કરે છે | It helps my task | `helps` |
| શું આ study માટે છે? | Is this for study? | `unsure.title` |
| હું તમારો answer યાદ રાખીશ. | I'll remember your answer. | `remember` |
| હા, study માટે | Yes, study | `yes_study` |
| {app} શેના માટે છે? | What is {app} for? | `group.title` |
| હું ખાલી એક જ વાર પૂછીશ. | I'll ask only once. | `group.once` |
| તમે એ dashboard પર change કરી શકો છો. | You can change it on the dashboard. | `group.change` |
| Continue કરવા ready છો? | Ready to continue? | `nudge.title` |
| Continue | Continue | `nudge.continue` |
| અત્યારે નહિ | Not now | `not_now` |
| હા | Yes | `yes` |
| ના | No | `no` |
| ઠીક છે | OK | `ok` |
| Undo | Undo | `undo` |
| થઈ ગયું | Done | `done` |
| શરૂ કરો | Start | `start` |
| {task}-નો time થઈ ગયો | Time for {task} | `reminder.title` |
| {start} થી {end} | {start} to {end} | `from_to` |
| {length} પછી | In {length} | `in_minutes` |
| {task} વારંવાર પાછળ ઠેલાય છે | {task} keeps moving | `decide.title` |
| મેં આને 3 વાર move કર્યું છે. | I moved it 3 times already. | `decide.detail` |
| હવે શું કરવું છે? | What should happen now? | `decide.note` |
| હમણાં કરીએ | Do it now | `decide.now` |
| નાનું કરો | Make it smaller | `decide.smaller` |
| છોડી દો | Drop it | `decide.drop` |
| શું તમે {task} finish કર્યું? | Did you finish {task}? | `finish.title` |
| કામનો આ ભાગ: {start} થી {end} | This part of the work: {start} to {end} | `finish.part` |
| Plan હતો: {start} થી {end} | Planned for: {start} to {end} | `finish.planned` |
| કામ ચાલુ છે: હજી {length}. | Still working: {length} more. | `finish.more` |
| કામ ચાલુ છે | Still working | `finish.working` |
| તમારો દિવસ બદલાઈ ગયો | Your day changed | `notice.title` |
| {who}-એ પસંદ કર્યું | Chosen by {who} | `notice.by` |
| {task} હવે {time} વાગ્યે છે | {task} moved to {time} | `change.moved` |
| {task} હવે {length} નું છે | {task} shortened to {length} | `change.shortened` |
| {task} drop થઈ ગયો | {task} dropped | `change.dropped` |
| {task} miss થઈ ગયું | {task} missed | `change.missed` |
| {task}-ના {length} માટે જગ્યા નથી | No room for {length} of {task} | `change.no_room` |
| {task} માટે તમારો નિર્ણય જોઈએ | {task} needs your decision | `change.asking` |
| બીજો {count} ફેરફાર | {count} more change | `change.more_one` |
| બીજા {count} ફેરફાર | {count} more changes | `change.more_many` |
| {task}-ની deadline પહેલાં છે | {task} is due first | `why.due_first` |
| આજે જગ્યા બચી નથી | no room left today | `why.other_day` |
| પછીનો ખાલી સમય | the next free time | `why.free` |
| {task} માટે જગ્યા કરવા | to make room for {task} | `why.room` |
| દિવસ બદલાઈ ગયો | the day changed | `why.day` |
| દિવસ બહુ ભરેલો છે | the day is too full | `why.full` |
| આવતા દિવસોમાં જગ્યા નથી | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| બંધ કરો | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| તમારો alarm ચૂકી ગયા | You missed an alarm | `alarm.missed` |
| Laptop sleep-માં હતું, અથવા ADA બંધ હતી. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| તે {length} સુધી વાગ્યો. | It rang for {length}. | `alarm.rang` |
| ભૂલતા નહિ | Don't forget | `goals.title` |
| ADA ખોલો | Open ADA | `goals.open` |
| આ અઠવાડિયે | This week | `goals.week` |
| આ મહિને | This month | `goals.month` |
| યાદ રાખો | Keep in mind | `goals.mind` |
| અને બીજા {count} | and {count} more | `goals.more` |
| તમારું અઠવાડિયું | Your week | `friends.title` |
| આજે {name} નો {length} અભ્યાસ થયો. હજી {need} મિનિટ, અને તમે બરાબરી પર. | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| આ અઠવાડિયે અત્યાર સુધી: ગયા અઠવાડિયા કરતાં {count} scroll ઓછા. | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| આ અઠવાડિયે અત્યાર સુધી: ગયા અઠવાડિયા કરતાં {length} વધુ અભ્યાસ. | So far this week: {length} more study than last week. | `friends.studied_more` |
| આજે હજી {need} મિનિટ, અને તમે તમારા ગયા અઠવાડિયાની બરાબર. | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| સતત {count} દિવસ. ખૂબ સરસ. | {count} days in a row. Nice work. | `friends.streak` |
| ડેશબોર્ડ ખૂલતું નથી | The dashboard can't open | `trouble.title` |
| બીજો કોઈ પ્રોગ્રામ પોર્ટ {port} વાપરે છે. | Another program uses port {port}. | `trouble.text` |
| Shorts અને Reels ની લિમિટ હજી કામ કરે છે. તે પ્રોગ્રામ બંધ કરો, પછી ADA બંધ કરીને ફરી ચાલુ કરો. | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| તમારો data બગડી ગયો હતો | Your data was damaged | `data.title` |
| ADA એ {day} ની copy પાછી મૂકી છે. | ADA went back to the copy from {day}. | `data.text` |
| કોઈ copy નહોતી, તેથી ADA ખાલી શરૂ થાય છે. | There was no copy, so ADA starts empty. | `data.none` |
| બગડેલી file હજી ADA ના folder માં છે. | The damaged file is still in ADA's folder. | `data.kept` |
| ADA બંધ કરીને ફરી ખોલો, જેથી તે પોતાને ઠીક કરી શકે. | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| તમારી disk લગભગ ભરાઈ ગઈ છે | Your disk is almost full | `disk.title` |
| થોડી જગ્યા ખાલી કરો, નહીં તો ADA તમારા ફેરફાર save નહીં કરી શકે. | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA નો એક ભાગ વારંવાર અટકી જાય છે | A part of ADA keeps failing | `part.title` |
| Shorts lock કામ કરતું નથી. | The Shorts lock isn't working. | `part.lock` |
| Timetable કામ કરતું નથી. | The timetable isn't working. | `part.timetable` |
| Alarm કામ કરતા નથી. | The alarms aren't working. | `part.alarms` |
| Guard કામ કરતું નથી. | The Guard isn't working. | `part.guard` |
| ADA {length} પછી ફરી પ્રયત્ન કરશે. તમે ADA બંધ કરીને ફરી ખોલી પણ શકો છો. | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| આજની Sarvam limit પૂરી થઈ | Today's Sarvam limit is reached | `calls.title` |
| આજે {count} calls થયા. ADA આવતીકાલ સુધી AI વગર કામ કરશે. | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| તમે Settings માં limit બદલી શકો છો. | You can change the limit in Settings. | `calls.change` |
| {task} હજી બાકી છે. | {task} is still left. | `say.left` |
| આજે {what} {length} થઈ ગઈ | {length} of {what} today | `limit.title` |
| તમારી limit {length} છે. | Your limit is {length}. | `limit.detail` |
| {task} માટે {time} વાગ્યે અટકી જાઓ | Stop at {time} for {task} | `stop.title` |
| એ પછી આના માટે પૂરતો સમય નહીં રહે. | After that, there isn't enough free time for it. | `stop.detail` |
| {task} માટે હવે extra સમય નથી બચ્યો | No spare time left for {task} | `spare.title` |
| આને આગળ ખસેડશો તો: {changes} | If you move it: {changes} | `spare.move` |
| આને બીજા દિવસે ખસેડી શકાય એમ નથી. | It can't move to a later day. | `spare.cant` |
| હમણાં શરૂ કરો | Start now | `start_now` |
| હજી {count} મિનિટ | {count} more minutes | `more_minutes` |
| Task આગળ ખસેડો | Move the task | `move_task` |
| આજે નહીં | Not today | `not_today` |
| આજ માટે {what} બસ | Enough {what} for today | `cover.title` |
| “{button}” દિવસમાં બે વાર ચાલે છે. | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| જવાબ આપો | Reply | `talk.reply` |
| હું સાંભળું છું | I'm listening | `talk.listening` |
| Microphone વધુમાં વધુ {count} second ચાલુ રહે છે. Recording save થતું નથી. | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| મોકલો | Send | `talk.send` |
| રદ કરો | Cancel | `talk.cancel` |
| વિચારવા દો | Let me think | `talk.thinking` |
| તમે: {text} | You: {text} | `talk.you` |
| જવાબ: {who} | Answer from {who} | `talk.by` |
| વાત કરો | Talk | `talk.again` |
| બંધ કરો | Close | `talk.close` |
| Settings ખોલો | Open Settings | `talk.settings` |
| એમ જ રહેવા દો | Leave it as it is | `talk.leave` |
| મને કંઈ સંભળાયું નહીં. કંઈ બદલાયું નથી. | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| મને સમજાયું નહીં. કંઈ બદલાયું નથી. | I didn't get that. Nothing was changed. | `talk.unclear` |
| વાત કરવા માટે મને તમારી Sarvam key જોઈએ. Settings માં નાખી શકો છો. | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| અત્યારે Sarvam સુધી પહોંચી શકતી નથી. કંઈ બદલાયું નથી. | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| તમે call માં છો, એટલે હું સાંભળતી નથી. | You're in a call, so I'm not listening. | `talk.call` |
| હું microphone વાપરી શકતી નથી. Windows ની microphone settings જુઓ. | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| એ થયું નહીં, એટલે કંઈ બદલાયું નથી. | That didn't work, so nothing was changed. | `talk.refused` |
| {task} શરૂ કરો | Start {task} | `talk.start_task` |
| {task} {length} પછી ફરી | {task} again in {length} | `talk.snooze` |
| {task} ને {time} પર ખસેડો | Move {task} to {time} | `talk.move` |
| {task} ને પછીના દિવસે ખસેડો | Move {task} to a later day | `talk.later` |
| {task} થઈ ગયું | {task} is done | `talk.done` |
| {task} કાઢી નાખો | Drop {task} | `talk.drop_task` |
| {task} ઉમેરો | Add {task} | `talk.add_task` |
| ભણવાનું શરૂ કરો | Start studying | `talk.start_study` |
| ભણવાનું બંધ કરો | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} મિનિટ | {count} minute | `minutes_one` |
| {count} મિનિટ | {count} minutes | `minutes_many` |
| {count} કલાક | {count} hour | `hours_one` |
| {count} કલાક | {count} hours | `hours_many` |
| કાલે | tomorrow | `tomorrow` |
| ગઈકાલે | yesterday | `yesterday` |
| સોમવાર | Mon | `mon` |
| મંગળવાર | Tue | `tue` |
| બુધવાર | Wed | `wed` |
| ગુરુવાર | Thu | `thu` |
| શુક્રવાર | Fri | `fri` |
| શનિવાર | Sat | `sat` |
| રવિવાર | Sun | `sun` |

**When ADA has a man's voice,** these are different:

| ગુજરાતી | English | Name |
|---|---|---|
| Laptop sleep-માં હતું, અથવા ADA બંધ હતો. | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| અત્યારે Sarvam સુધી પહોંચી શકતો નથી. કંઈ બદલાયું નથી. | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| તમે call માં છો, એટલે હું સાંભળતો નથી. | You're in a call, so I'm not listening. | `talk.call` |
| હું microphone વાપરી શકતો નથી. Windows ની microphone settings જુઓ. | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |

## Punjabi

ਪੰਜਾਬੀ, in `pa.json`. ADA's voice is `harpreet_pa_narration`.

| ਪੰਜਾਬੀ | English | Name |
|---|---|---|
| ਮੈਂ {robot} ਹਾਂ। {task} ਤੁਹਾਡਾ wait ਕਰ ਰਿਹਾ ਹੈ। | {robot} here. {task} is waiting. | `say.lock_task` |
| ਮੈਂ {robot} ਹਾਂ। Feed ਹੁਣ lock ਹੈ। | {robot} here. The feed is locked. | `say.lock` |
| {task} ਦਾ time ਹੋ ਗਿਆ। | it's time for {task}. | `say.reminder` |
| Continue ਕਰੀਏ? | Continue? | `say.continue` |
| ਮੈਂ {task} ਛੋਟਾ ਕਰ ਦਿੱਤਾ। | I made {task} shorter. | `say.shortened` |
| ਮੈਂ {task} drop ਕਰ ਦਿੱਤਾ। | I dropped {task}. | `say.dropped` |
| ਤੁਸੀਂ {task} {position} 'ਤੇ pause ਕੀਤਾ ਸੀ। | You paused {task} at {position}. | `paused.task_at` |
| ਤੁਸੀਂ {task} pause ਕੀਤਾ ਸੀ। | You paused {task}. | `paused.task` |
| ਤੁਸੀਂ ਆਪਣਾ study video {position} 'ਤੇ pause ਕੀਤਾ ਸੀ। | You paused your study video at {position}. | `paused.video_at` |
| ਤੁਸੀਂ ਆਪਣਾ study video pause ਕੀਤਾ ਸੀ। | You paused your study video. | `paused.video` |
| Feed lock ਹੋ ਗਈ | Feed locked | `lock.title` |
| Shorts ਅਤੇ Reels {time} 'ਤੇ ਦੁਬਾਰਾ ਖੁੱਲ੍ਹਣਗੇ। | Shorts and Reels open again at {time}. | `lock.until` |
| ਮੇਰੇ task 'ਤੇ ਵਾਪਸ | Back to my task | `lock.back` |
| ਇਹ tab close ਕਰੋ | Close this tab | `lock.close` |
| ਅਗਲਾ: {task} | Next: {task} | `next` |
| ਕੋਈ task set ਨਹੀਂ ਹੈ। ADA ਦੇ dashboard ਤੋਂ ਇੱਕ add ਕਰੋ। | No task set. Add one from ADA's dashboard. | `no_task` |
| ਮੈਂ ADA ਹਾਂ | ADA here | `entry.title` |
| ਤੁਹਾਡੇ ਕੋਲ {count} scroll ਬਾਕੀ ਹੈ। | You have {count} scroll left. | `entry.left_one` |
| ਤੁਹਾਡੇ ਕੋਲ {count} scrolls ਬਾਕੀ ਹਨ। | You have {count} scrolls left. | `entry.left_many` |
| Task start ਕਰੋ | Start task | `start_task` |
| ਮੈਨੂੰ ਇਹ video ਚਾਹੀਦਾ ਹੈ | I need this video | `need_video` |
| ਇਹ ਇੱਕ distraction ਲੱਗਦਾ ਹੈ | This looks like a distraction | `distraction.title` |
| ਇਹ study ਲਈ ਹੈ | This is for study | `for_study` |
| ਇਹ study ਹੈ, ਪਰ ਇਸ task ਲਈ ਨਹੀਂ | Study, but not for this task | `aside.title` |
| ਇਹ ਮੇਰੇ task ਵਿੱਚ help ਕਰਦਾ ਹੈ | It helps my task | `helps` |
| ਕੀ ਇਹ study ਲਈ ਹੈ? | Is this for study? | `unsure.title` |
| ਮੈਂ ਤੁਹਾਡਾ answer ਯਾਦ ਰੱਖਾਂਗੀ। | I'll remember your answer. | `remember` |
| ਹਾਂ, study ਲਈ | Yes, study | `yes_study` |
| {app} ਕਿਸ ਲਈ ਹੈ? | What is {app} for? | `group.title` |
| ਮੈਂ ਇੱਕ ਵਾਰੀ ਹੀ ਪੁੱਛਾਂਗੀ। | I'll ask only once. | `group.once` |
| ਤੁਸੀਂ ਇਹ dashboard 'ਤੇ change ਕਰ ਸਕਦੇ ਹੋ। | You can change it on the dashboard. | `group.change` |
| ਕੀ ਤੁਸੀਂ continue ਕਰਨ ਲਈ ready ਹੋ? | Ready to continue? | `nudge.title` |
| Continue ਕਰੋ | Continue | `nudge.continue` |
| ਹੁਣ ਨਹੀਂ | Not now | `not_now` |
| ਹਾਂ | Yes | `yes` |
| ਨਹੀਂ | No | `no` |
| ਠੀਕ ਹੈ | OK | `ok` |
| Undo | Undo | `undo` |
| ਹੋ ਗਿਆ | Done | `done` |
| ਸ਼ੁਰੂ ਕਰੋ | Start | `start` |
| {task} ਦਾ time ਹੋ ਗਿਆ | Time for {task} | `reminder.title` |
| {start} ਤੋਂ {end} ਤੱਕ | {start} to {end} | `from_to` |
| {length} ਬਾਅਦ | In {length} | `in_minutes` |
| {task} ਵਾਰ-ਵਾਰ ਟਲ ਰਿਹਾ ਹੈ | {task} keeps moving | `decide.title` |
| ਮੈਂ ਇਹਨੂੰ 3 ਵਾਰ move ਕਰ ਚੁੱਕੀ ਹਾਂ। | I moved it 3 times already. | `decide.detail` |
| ਹੁਣ ਕੀ ਕਰਨਾ ਹੈ? | What should happen now? | `decide.note` |
| ਹੁਣੇ ਕਰੀਏ | Do it now | `decide.now` |
| ਛੋਟਾ ਕਰੋ | Make it smaller | `decide.smaller` |
| ਛੱਡ ਦਿਓ | Drop it | `decide.drop` |
| ਕੀ ਤੁਸੀਂ {task} finish ਕਰ ਲਿਆ? | Did you finish {task}? | `finish.title` |
| ਕੰਮ ਦਾ ਇਹ ਹਿੱਸਾ: {start} ਤੋਂ {end} ਤੱਕ | This part of the work: {start} to {end} | `finish.part` |
| Plan ਸੀ: {start} ਤੋਂ {end} ਤੱਕ | Planned for: {start} to {end} | `finish.planned` |
| ਕੰਮ ਜਾਰੀ ਹੈ: {length} ਹੋਰ। | Still working: {length} more. | `finish.more` |
| ਕੰਮ ਜਾਰੀ ਹੈ | Still working | `finish.working` |
| ਤੁਹਾਡਾ ਦਿਨ ਬਦਲ ਗਿਆ | Your day changed | `notice.title` |
| {who} ਨੇ ਚੁਣਿਆ | Chosen by {who} | `notice.by` |
| {task} ਹੁਣ {time} 'ਤੇ ਹੈ | {task} moved to {time} | `change.moved` |
| {task} ਹੁਣ {length} ਦਾ ਹੈ | {task} shortened to {length} | `change.shortened` |
| {task} drop ਹੋ ਗਿਆ | {task} dropped | `change.dropped` |
| {task} miss ਹੋ ਗਿਆ | {task} missed | `change.missed` |
| {task} ਦੇ {length} ਲਈ ਜਗ੍ਹਾ ਨਹੀਂ ਹੈ | No room for {length} of {task} | `change.no_room` |
| {task} ਲਈ ਤੁਹਾਡਾ ਫ਼ੈਸਲਾ ਚਾਹੀਦਾ ਹੈ | {task} needs your decision | `change.asking` |
| {count} ਹੋਰ ਬਦਲਾਅ | {count} more change | `change.more_one` |
| {count} ਹੋਰ ਬਦਲਾਅ | {count} more changes | `change.more_many` |
| {task} ਦੀ deadline ਪਹਿਲਾਂ ਹੈ | {task} is due first | `why.due_first` |
| ਅੱਜ ਜਗ੍ਹਾ ਨਹੀਂ ਬਚੀ | no room left today | `why.other_day` |
| ਅਗਲਾ ਖਾਲੀ ਸਮਾਂ | the next free time | `why.free` |
| {task} ਲਈ ਜਗ੍ਹਾ ਬਣਾਉਣ ਲਈ | to make room for {task} | `why.room` |
| ਦਿਨ ਬਦਲ ਗਿਆ | the day changed | `why.day` |
| ਦਿਨ ਬਹੁਤ ਭਰਿਆ ਹੋਇਆ ਹੈ | the day is too full | `why.full` |
| ਅਗਲੇ ਦਿਨਾਂ ਵਿੱਚ ਜਗ੍ਹਾ ਨਹੀਂ ਹੈ | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| ਬੰਦ ਕਰੋ | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| ਤੁਹਾਡਾ alarm ਖੁੰਝ ਗਿਆ | You missed an alarm | `alarm.missed` |
| Laptop sleep ਵਿੱਚ ਸੀ, ਜਾਂ ADA ਬੰਦ ਸੀ। | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| ਇਹ {length} ਤੱਕ ਵੱਜਿਆ। | It rang for {length}. | `alarm.rang` |
| ਭੁੱਲ ਨਾ ਜਾਇਓ | Don't forget | `goals.title` |
| ADA ਖੋਲ੍ਹੋ | Open ADA | `goals.open` |
| ਇਸ ਹਫ਼ਤੇ | This week | `goals.week` |
| ਇਸ ਮਹੀਨੇ | This month | `goals.month` |
| ਯਾਦ ਰੱਖੋ | Keep in mind | `goals.mind` |
| ਅਤੇ {count} ਹੋਰ | and {count} more | `goals.more` |
| ਤੁਹਾਡਾ ਹਫ਼ਤਾ | Your week | `friends.title` |
| ਅੱਜ {name} ਦੀ {length} ਪੜ੍ਹਾਈ ਹੋਈ। {need} ਮਿੰਟ ਹੋਰ, ਤਾਂ ਤੁਸੀਂ ਬਰਾਬਰੀ 'ਤੇ। | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| ਇਸ ਹਫ਼ਤੇ ਹੁਣ ਤੱਕ: ਪਿਛਲੇ ਹਫ਼ਤੇ ਨਾਲੋਂ {count} scroll ਘੱਟ। | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| ਇਸ ਹਫ਼ਤੇ ਹੁਣ ਤੱਕ: ਪਿਛਲੇ ਹਫ਼ਤੇ ਨਾਲੋਂ {length} ਵੱਧ ਪੜ੍ਹਾਈ। | So far this week: {length} more study than last week. | `friends.studied_more` |
| ਅੱਜ {need} ਮਿੰਟ ਹੋਰ, ਤਾਂ ਤੁਸੀਂ ਆਪਣੇ ਪਿਛਲੇ ਹਫ਼ਤੇ ਦੇ ਬਰਾਬਰ। | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| ਲਗਾਤਾਰ {count} ਦਿਨ। ਬਹੁਤ ਵਧੀਆ। | {count} days in a row. Nice work. | `friends.streak` |
| ਡੈਸ਼ਬੋਰਡ ਨਹੀਂ ਖੁੱਲ੍ਹ ਰਿਹਾ | The dashboard can't open | `trouble.title` |
| ਕੋਈ ਹੋਰ ਪ੍ਰੋਗਰਾਮ ਪੋਰਟ {port} ਵਰਤ ਰਿਹਾ ਹੈ। | Another program uses port {port}. | `trouble.text` |
| Shorts ਅਤੇ Reels ਦੀ ਲਿਮਿਟ ਹਾਲੇ ਵੀ ਕੰਮ ਕਰ ਰਹੀ ਹੈ। ਉਹ ਪ੍ਰੋਗਰਾਮ ਬੰਦ ਕਰੋ, ਫਿਰ ADA ਬੰਦ ਕਰਕੇ ਦੁਬਾਰਾ ਚਾਲੂ ਕਰੋ। | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| ਤੁਹਾਡਾ data ਖਰਾਬ ਹੋ ਗਿਆ ਸੀ | Your data was damaged | `data.title` |
| ADA ਨੇ {day} ਦੀ copy ਵਾਪਸ ਲਗਾ ਦਿੱਤੀ ਹੈ। | ADA went back to the copy from {day}. | `data.text` |
| ਕੋਈ copy ਨਹੀਂ ਸੀ, ਇਸ ਲਈ ADA ਖਾਲੀ ਸ਼ੁਰੂ ਹੋ ਰਹੀ ਹੈ। | There was no copy, so ADA starts empty. | `data.none` |
| ਖਰਾਬ file ਅਜੇ ਵੀ ADA ਦੇ folder ਵਿੱਚ ਹੈ। | The damaged file is still in ADA's folder. | `data.kept` |
| ADA ਨੂੰ ਬੰਦ ਕਰਕੇ ਫਿਰ ਖੋਲ੍ਹੋ, ਤਾਂ ਜੋ ਉਹ ਆਪਣੇ ਆਪ ਨੂੰ ਠੀਕ ਕਰ ਸਕੇ। | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| ਤੁਹਾਡੀ disk ਲਗਭਗ ਭਰ ਗਈ ਹੈ | Your disk is almost full | `disk.title` |
| ਥੋੜ੍ਹੀ ਜਗ੍ਹਾ ਖਾਲੀ ਕਰੋ, ਤਾਂ ਜੋ ADA ਤੁਹਾਡੀਆਂ ਤਬਦੀਲੀਆਂ save ਕਰ ਸਕੇ। | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA ਦਾ ਇੱਕ ਹਿੱਸਾ ਵਾਰ-ਵਾਰ ਰੁਕ ਰਿਹਾ ਹੈ | A part of ADA keeps failing | `part.title` |
| Shorts lock ਕੰਮ ਨਹੀਂ ਕਰ ਰਿਹਾ। | The Shorts lock isn't working. | `part.lock` |
| Timetable ਕੰਮ ਨਹੀਂ ਕਰ ਰਿਹਾ। | The timetable isn't working. | `part.timetable` |
| Alarm ਕੰਮ ਨਹੀਂ ਕਰ ਰਹੇ। | The alarms aren't working. | `part.alarms` |
| Guard ਕੰਮ ਨਹੀਂ ਕਰ ਰਿਹਾ। | The Guard isn't working. | `part.guard` |
| ADA {length} ਬਾਅਦ ਫਿਰ ਕੋਸ਼ਿਸ਼ ਕਰੇਗੀ। ਤੁਸੀਂ ADA ਨੂੰ ਬੰਦ ਕਰਕੇ ਫਿਰ ਖੋਲ੍ਹ ਵੀ ਸਕਦੇ ਹੋ। | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| ਅੱਜ ਦੀ Sarvam limit ਪੂਰੀ ਹੋ ਗਈ | Today's Sarvam limit is reached | `calls.title` |
| ਅੱਜ {count} calls ਹੋ ਗਈਆਂ। ADA ਕੱਲ੍ਹ ਤੱਕ AI ਤੋਂ ਬਿਨਾਂ ਕੰਮ ਕਰੇਗੀ। | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| ਤੁਸੀਂ Settings ਵਿੱਚ limit ਬਦਲ ਸਕਦੇ ਹੋ। | You can change the limit in Settings. | `calls.change` |
| {task} ਅਜੇ ਬਾਕੀ ਹੈ। | {task} is still left. | `say.left` |
| ਅੱਜ {what} ਦੇ {length} ਹੋ ਗਏ | {length} of {what} today | `limit.title` |
| ਤੁਹਾਡੀ limit {length} ਹੈ। | Your limit is {length}. | `limit.detail` |
| {task} ਲਈ {time} 'ਤੇ ਰੁਕ ਜਾਓ | Stop at {time} for {task} | `stop.title` |
| ਉਸ ਤੋਂ ਬਾਅਦ ਇਸ ਲਈ ਪੂਰਾ ਸਮਾਂ ਨਹੀਂ ਬਚੇਗਾ। | After that, there isn't enough free time for it. | `stop.detail` |
| {task} ਲਈ ਹੁਣ extra ਸਮਾਂ ਨਹੀਂ ਬਚਿਆ | No spare time left for {task} | `spare.title` |
| ਇਸਨੂੰ ਅੱਗੇ ਪਾਉਣ 'ਤੇ: {changes} | If you move it: {changes} | `spare.move` |
| ਇਸਨੂੰ ਕਿਸੇ ਹੋਰ ਦਿਨ 'ਤੇ ਨਹੀਂ ਪਾ ਸਕਦੇ। | It can't move to a later day. | `spare.cant` |
| ਹੁਣੇ ਸ਼ੁਰੂ ਕਰੋ | Start now | `start_now` |
| {count} ਮਿੰਟ ਹੋਰ | {count} more minutes | `more_minutes` |
| Task ਅੱਗੇ ਪਾਓ | Move the task | `move_task` |
| ਅੱਜ ਨਹੀਂ | Not today | `not_today` |
| ਅੱਜ ਲਈ {what} ਬਹੁਤ ਹੋ ਗਿਆ | Enough {what} for today | `cover.title` |
| “{button}” ਦਿਨ ਵਿੱਚ ਦੋ ਵਾਰ ਚੱਲਦਾ ਹੈ। | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| ਜਵਾਬ ਦਿਓ | Reply | `talk.reply` |
| ਮੈਂ ਸੁਣ ਰਹੀ ਹਾਂ | I'm listening | `talk.listening` |
| Microphone ਵੱਧ ਤੋਂ ਵੱਧ {count} second ਲਈ on ਹੈ। Recording save ਨਹੀਂ ਹੁੰਦੀ। | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| ਭੇਜੋ | Send | `talk.send` |
| ਰੱਦ ਕਰੋ | Cancel | `talk.cancel` |
| ਸੋਚਣ ਦਿਓ | Let me think | `talk.thinking` |
| ਤੁਸੀਂ: {text} | You: {text} | `talk.you` |
| ਜਵਾਬ: {who} | Answer from {who} | `talk.by` |
| ਗੱਲ ਕਰੋ | Talk | `talk.again` |
| ਬੰਦ ਕਰੋ | Close | `talk.close` |
| Settings ਖੋਲ੍ਹੋ | Open Settings | `talk.settings` |
| ਇੰਝ ਹੀ ਰਹਿਣ ਦਿਓ | Leave it as it is | `talk.leave` |
| ਮੈਨੂੰ ਕੁਝ ਸੁਣਾਈ ਨਹੀਂ ਦਿੱਤਾ। ਕੁਝ ਨਹੀਂ ਬਦਲਿਆ। | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| ਮੈਨੂੰ ਸਮਝ ਨਹੀਂ ਆਈ। ਕੁਝ ਨਹੀਂ ਬਦਲਿਆ। | I didn't get that. Nothing was changed. | `talk.unclear` |
| ਗੱਲ ਕਰਨ ਲਈ ਮੈਨੂੰ ਤੁਹਾਡੀ Sarvam key ਚਾਹੀਦੀ ਹੈ। Settings ਵਿੱਚ ਪਾ ਸਕਦੇ ਹੋ। | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| ਹੁਣੇ Sarvam ਤੱਕ ਨਹੀਂ ਪਹੁੰਚ ਪਾ ਰਹੀ। ਕੁਝ ਨਹੀਂ ਬਦਲਿਆ। | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| ਤੁਸੀਂ call 'ਤੇ ਹੋ, ਇਸ ਲਈ ਮੈਂ ਨਹੀਂ ਸੁਣ ਰਹੀ। | You're in a call, so I'm not listening. | `talk.call` |
| ਮੈਂ microphone ਨਹੀਂ ਵਰਤ ਪਾ ਰਹੀ। Windows ਦੀਆਂ microphone settings ਦੇਖੋ। | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| ਇਹ ਨਹੀਂ ਹੋਇਆ, ਇਸ ਲਈ ਕੁਝ ਨਹੀਂ ਬਦਲਿਆ। | That didn't work, so nothing was changed. | `talk.refused` |
| {task} ਸ਼ੁਰੂ ਕਰੋ | Start {task} | `talk.start_task` |
| {task} {length} ਬਾਅਦ ਫਿਰ | {task} again in {length} | `talk.snooze` |
| {task} ਨੂੰ {time} 'ਤੇ ਕਰੋ | Move {task} to {time} | `talk.move` |
| {task} ਨੂੰ ਬਾਅਦ ਦੇ ਦਿਨ 'ਤੇ ਕਰੋ | Move {task} to a later day | `talk.later` |
| {task} ਹੋ ਗਿਆ | {task} is done | `talk.done` |
| {task} ਹਟਾਓ | Drop {task} | `talk.drop_task` |
| {task} ਜੋੜੋ | Add {task} | `talk.add_task` |
| ਪੜ੍ਹਾਈ ਸ਼ੁਰੂ ਕਰੋ | Start studying | `talk.start_study` |
| ਪੜ੍ਹਾਈ ਰੋਕੋ | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} ਮਿੰਟ | {count} minute | `minutes_one` |
| {count} ਮਿੰਟ | {count} minutes | `minutes_many` |
| {count} ਘੰਟਾ | {count} hour | `hours_one` |
| {count} ਘੰਟੇ | {count} hours | `hours_many` |
| ਕੱਲ੍ਹ | tomorrow | `tomorrow` |
| ਕੱਲ੍ਹ | yesterday | `yesterday` |
| ਸੋਮਵਾਰ | Mon | `mon` |
| ਮੰਗਲਵਾਰ | Tue | `tue` |
| ਬੁੱਧਵਾਰ | Wed | `wed` |
| ਵੀਰਵਾਰ | Thu | `thu` |
| ਸ਼ੁੱਕਰਵਾਰ | Fri | `fri` |
| ਸ਼ਨੀਵਾਰ | Sat | `sat` |
| ਐਤਵਾਰ | Sun | `sun` |

**When ADA has a man's voice,** these are different:

| ਪੰਜਾਬੀ | English | Name |
|---|---|---|
| ਮੈਂ ਤੁਹਾਡਾ answer ਯਾਦ ਰੱਖਾਂਗਾ। | I'll remember your answer. | `remember` |
| ਮੈਂ ਇੱਕ ਵਾਰੀ ਹੀ ਪੁੱਛਾਂਗਾ। | I'll ask only once. | `group.once` |
| ਕੋਈ copy ਨਹੀਂ ਸੀ, ਇਸ ਲਈ ADA ਖਾਲੀ ਸ਼ੁਰੂ ਹੋ ਰਿਹਾ ਹੈ। | There was no copy, so ADA starts empty. | `data.none` |
| ADA {length} ਬਾਅਦ ਫਿਰ ਕੋਸ਼ਿਸ਼ ਕਰੇਗਾ। ਤੁਸੀਂ ADA ਨੂੰ ਬੰਦ ਕਰਕੇ ਫਿਰ ਖੋਲ੍ਹ ਵੀ ਸਕਦੇ ਹੋ। | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| ਅੱਜ {count} calls ਹੋ ਗਈਆਂ। ADA ਕੱਲ੍ਹ ਤੱਕ AI ਤੋਂ ਬਿਨਾਂ ਕੰਮ ਕਰੇਗਾ। | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| ਮੈਂ ਸੁਣ ਰਿਹਾ ਹਾਂ | I'm listening | `talk.listening` |
| ਹੁਣੇ Sarvam ਤੱਕ ਨਹੀਂ ਪਹੁੰਚ ਪਾ ਰਿਹਾ। ਕੁਝ ਨਹੀਂ ਬਦਲਿਆ। | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| ਤੁਸੀਂ call 'ਤੇ ਹੋ, ਇਸ ਲਈ ਮੈਂ ਨਹੀਂ ਸੁਣ ਰਿਹਾ। | You're in a call, so I'm not listening. | `talk.call` |
| ਮੈਂ microphone ਨਹੀਂ ਵਰਤ ਪਾ ਰਿਹਾ। Windows ਦੀਆਂ microphone settings ਦੇਖੋ। | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |

## Odia

ଓଡ଼ିଆ, in `or.json`. ADA's voice is `rashmita_or_companion`.

| ଓଡ଼ିଆ | English | Name |
|---|---|---|
| ମୁଁ {robot}। {task} ଆପଣଙ୍କୁ wait କରୁଛି। | {robot} here. {task} is waiting. | `say.lock_task` |
| ମୁଁ {robot}। Feed ଏବେ lock ଅଛି। | {robot} here. The feed is locked. | `say.lock` |
| {task}-ର time ହୋଇଗଲା। | it's time for {task}. | `say.reminder` |
| Continue କରିବେ? | Continue? | `say.continue` |
| ମୁଁ {task}-କୁ ଛୋଟ କରିଦେଲି। | I made {task} shorter. | `say.shortened` |
| ମୁଁ {task} drop କରିଦେଇଛି। | I dropped {task}. | `say.dropped` |
| ଆପଣ {task}-ଟିକୁ {position}-ରେ pause କରିଥିଲେ। | You paused {task} at {position}. | `paused.task_at` |
| ଆପଣ {task}-ଟିକୁ pause କରିଥିଲେ। | You paused {task}. | `paused.task` |
| ଆପଣ ଆପଣଙ୍କର study video-ଟି {position}-ରେ pause କରିଥିଲେ। | You paused your study video at {position}. | `paused.video_at` |
| ଆପଣ ଆପଣଙ୍କର study video-ଟି pause କରିଥିଲେ। | You paused your study video. | `paused.video` |
| Feed lock ହୋଇଗଲା | Feed locked | `lock.title` |
| Shorts ଏବଂ Reels {time}-ରେ ପୁଣି ଖୋଲିବ। | Shorts and Reels open again at {time}. | `lock.until` |
| ମୋ task-କୁ ଫେରିବା | Back to my task | `lock.back` |
| ଏହି tab-ଟିକୁ close କରନ୍ତୁ | Close this tab | `lock.close` |
| ପରେ: {task} | Next: {task} | `next` |
| କୌଣସି task set ହୋଇନାହିଁ। ADA-ର dashboard-ରୁ ଗୋଟିଏ add କରନ୍ତୁ। | No task set. Add one from ADA's dashboard. | `no_task` |
| ମୁଁ ADA | ADA here | `entry.title` |
| ଆପଣଙ୍କ ପାଖରେ {count} scroll ବାକି ଅଛି। | You have {count} scroll left. | `entry.left_one` |
| ଆପଣଙ୍କ ପାଖରେ {count} scrolls ବାକି ଅଛି। | You have {count} scrolls left. | `entry.left_many` |
| Task start କରନ୍ତୁ | Start task | `start_task` |
| ମୋତେ ଏହି video-ଟି ଦରକାର | I need this video | `need_video` |
| ଏଇଟା ଟିକେ distraction ପରି ଲାଗୁଛି | This looks like a distraction | `distraction.title` |
| ଏହା study ପାଇଁ | This is for study | `for_study` |
| ଏହା study, କିନ୍ତୁ ଏହି task ପାଇଁ ନୁହେଁ | Study, but not for this task | `aside.title` |
| ଏହା ମୋର task-କୁ help କରେ | It helps my task | `helps` |
| ଏହା study ପାଇଁ କି? | Is this for study? | `unsure.title` |
| ମୁଁ ଆପଣଙ୍କ answer-ଟା ମନେ ରଖିବି। | I'll remember your answer. | `remember` |
| ହଁ, study ପାଇଁ | Yes, study | `yes_study` |
| {app} କଣ ପାଇଁ? | What is {app} for? | `group.title` |
| ମୁଁ କେବଳ ଥରେ ପଚାରିବି। | I'll ask only once. | `group.once` |
| ଆପଣ dashboard-ରେ ଏହାକୁ change କରିପାରିବେ। | You can change it on the dashboard. | `group.change` |
| Continue କରିବାକୁ ready ଅଛନ୍ତି କି? | Ready to continue? | `nudge.title` |
| Continue କରନ୍ତୁ | Continue | `nudge.continue` |
| ଏବେ ନୁହେଁ | Not now | `not_now` |
| ହଁ | Yes | `yes` |
| ନା | No | `no` |
| ଠିକ ଅଛି | OK | `ok` |
| Undo | Undo | `undo` |
| ହୋଇଗଲା | Done | `done` |
| ଆରମ୍ଭ କରନ୍ତୁ | Start | `start` |
| {task}-ର time ହୋଇଗଲା | Time for {task} | `reminder.title` |
| {start} ରୁ {end} ପର୍ଯ୍ୟନ୍ତ | {start} to {end} | `from_to` |
| {length} ପରେ | In {length} | `in_minutes` |
| {task} ବାରମ୍ବାର ଘୁଞ୍ଚିଯାଉଛି | {task} keeps moving | `decide.title` |
| ମୁଁ ଏହାକୁ 3 ଥର move କରିସାରିଛି। | I moved it 3 times already. | `decide.detail` |
| ଏବେ କଣ କରିବା? | What should happen now? | `decide.note` |
| ଏବେ କରିବା | Do it now | `decide.now` |
| ଛୋଟ କରନ୍ତୁ | Make it smaller | `decide.smaller` |
| ଛାଡ଼ିଦିଅନ୍ତୁ | Drop it | `decide.drop` |
| ଆପଣ {task}-ଟା finish କରିଦେଲେଣି କି? | Did you finish {task}? | `finish.title` |
| କାମର ଏହି ଅଂଶ: {start} ରୁ {end} ପର୍ଯ୍ୟନ୍ତ | This part of the work: {start} to {end} | `finish.part` |
| Plan ଥିଲା: {start} ରୁ {end} ପର୍ଯ୍ୟନ୍ତ | Planned for: {start} to {end} | `finish.planned` |
| କାମ ଚାଲିଛି: ଆଉ {length}। | Still working: {length} more. | `finish.more` |
| କାମ ଚାଲିଛି | Still working | `finish.working` |
| ଆପଣଙ୍କ ଦିନ ବଦଳିଗଲା | Your day changed | `notice.title` |
| {who} ବାଛିଛି | Chosen by {who} | `notice.by` |
| {task} ଏବେ {time}-ରେ | {task} moved to {time} | `change.moved` |
| {task} ଏବେ {length}-ର | {task} shortened to {length} | `change.shortened` |
| {task} drop ହୋଇଗଲା | {task} dropped | `change.dropped` |
| {task} miss ହୋଇଗଲା | {task} missed | `change.missed` |
| {task}-ର {length} ପାଇଁ ଜାଗା ନାହିଁ | No room for {length} of {task} | `change.no_room` |
| {task} ପାଇଁ ଆପଣଙ୍କ ନିଷ୍ପତ୍ତି ଦରକାର | {task} needs your decision | `change.asking` |
| ଆଉ {count}ଟି ପରିବର୍ତ୍ତନ | {count} more change | `change.more_one` |
| ଆଉ {count}ଟି ପରିବର୍ତ୍ତନ | {count} more changes | `change.more_many` |
| {task}-ର deadline ଆଗ | {task} is due first | `why.due_first` |
| ଆଜି ଆଉ ଜାଗା ନାହିଁ | no room left today | `why.other_day` |
| ପରବର୍ତ୍ତୀ ଖାଲି ସମୟ | the next free time | `why.free` |
| {task} ପାଇଁ ଜାଗା କରିବାକୁ | to make room for {task} | `why.room` |
| ଦିନ ବଦଳିଗଲା | the day changed | `why.day` |
| ଦିନଟା ବହୁତ ଭରା | the day is too full | `why.full` |
| ଆଗାମୀ ଦିନରେ ଜାଗା ନାହିଁ | no room in the next days | `why.none` |
| Alarm | Alarm | `alarm` |
| ବନ୍ଦ କରନ୍ତୁ | Stop | `alarm.stop` |
| Snooze {length} | Snooze {length} | `alarm.snooze` |
| ଆପଣଙ୍କର alarm miss ହୋଇଗଲା | You missed an alarm | `alarm.missed` |
| Laptop sleep-ରେ ଥିଲା, କିମ୍ବା ADA ବନ୍ଦ ଥିଲା। | The laptop was asleep, or ADA was closed. | `alarm.asleep` |
| ଏହା {length} ଧରି ବାଜିଲା। | It rang for {length}. | `alarm.rang` |
| ଭୁଲିଯାଆନ୍ତୁ ନାହିଁ | Don't forget | `goals.title` |
| ADA ଖୋଲନ୍ତୁ | Open ADA | `goals.open` |
| ଏହି ସପ୍ତାହରେ | This week | `goals.week` |
| ଏହି ମାସରେ | This month | `goals.month` |
| ମନେ ରଖନ୍ତୁ | Keep in mind | `goals.mind` |
| ଏବଂ ଆଉ {count}ଟି | and {count} more | `goals.more` |
| ଆପଣଙ୍କ ସପ୍ତାହ | Your week | `friends.title` |
| ଆଜି {name} {length} ପଢ଼ିଛନ୍ତି। ଆଉ {need} ମିନିଟ ପଢ଼ିଲେ ଆପଣ ବି ସମାନ। | {name} studied {length} today. {need} more minutes and you catch up. | `friends.catch_up` |
| ଏହି ସପ୍ତାହରେ ଏପର୍ଯ୍ୟନ୍ତ: ଗତ ସପ୍ତାହଠାରୁ {count} scroll କମ୍। | So far this week: {count} scrolls less than last week. | `friends.scrolled_less` |
| ଏହି ସପ୍ତାହରେ ଏପର୍ଯ୍ୟନ୍ତ: ଗତ ସପ୍ତାହଠାରୁ {length} ଅଧିକ ପଢ଼ା। | So far this week: {length} more study than last week. | `friends.studied_more` |
| ଆଜି ଆଉ {need} ମିନିଟ ପଢ଼ିଲେ ଆପଣ ନିଜ ଗତ ସପ୍ତାହ ସହ ସମାନ। | {need} more minutes today and you are level with your own last week. | `friends.own_week` |
| ଲଗାତାର {count} ଦିନ। ବହୁତ ଭଲ। | {count} days in a row. Nice work. | `friends.streak` |
| ଡ୍ୟାସବୋର୍ଡ ଖୋଲୁନାହିଁ | The dashboard can't open | `trouble.title` |
| ଅନ୍ୟ ଏକ ପ୍ରୋଗ୍ରାମ ପୋର୍ଟ {port} ବ୍ୟବହାର କରୁଛି। | Another program uses port {port}. | `trouble.text` |
| Shorts ଓ Reels ର ସୀମା ଏବେ ବି କାମ କରୁଛି। ସେହି ପ୍ରୋଗ୍ରାମ ବନ୍ଦ କରନ୍ତୁ, ତାପରେ ADA ବନ୍ଦ କରି ପୁଣି ଆରମ୍ଭ କରନ୍ତୁ। | The limit for Shorts and Reels still works. Close that program, then quit ADA and start it again. | `trouble.why` |
| ଆପଣଙ୍କ data ଖରାପ ହୋଇଯାଇଥିଲା | Your data was damaged | `data.title` |
| ADA {day} ର copy କୁ ଫେରିଯାଇଛି। | ADA went back to the copy from {day}. | `data.text` |
| କୌଣସି copy ନଥିଲା, ତେଣୁ ADA ଖାଲି ଆରମ୍ଭ ହେଉଛି। | There was no copy, so ADA starts empty. | `data.none` |
| ଖରାପ file ଏବେ ବି ADA ର folder ରେ ଅଛି। | The damaged file is still in ADA's folder. | `data.kept` |
| ADA କୁ ବନ୍ଦ କରି ପୁଣି ଖୋଲନ୍ତୁ, ତାହେଲେ ସେ ନିଜକୁ ଠିକ କରିପାରିବ। | Quit ADA and open it again, so that it can repair itself. | `data.now` |
| ଆପଣଙ୍କ disk ପ୍ରାୟ ଭର୍ତ୍ତି ହୋଇଗଲାଣି | Your disk is almost full | `disk.title` |
| କିଛି ଜାଗା ଖାଲି କରନ୍ତୁ, ନହେଲେ ADA ଆପଣଙ୍କ ପରିବର୍ତ୍ତନ save କରିପାରିବ ନାହିଁ। | Free some space, or ADA can't save your changes. | `disk.text` |
| ADA ର ଗୋଟିଏ ଅଂଶ ବାରମ୍ବାର ବନ୍ଦ ହୋଇଯାଉଛି | A part of ADA keeps failing | `part.title` |
| Shorts lock କାମ କରୁନାହିଁ। | The Shorts lock isn't working. | `part.lock` |
| Timetable କାମ କରୁନାହିଁ। | The timetable isn't working. | `part.timetable` |
| Alarm କାମ କରୁନାହିଁ। | The alarms aren't working. | `part.alarms` |
| Guard କାମ କରୁନାହିଁ। | The Guard isn't working. | `part.guard` |
| ADA {length} ପରେ ପୁଣି ଚେଷ୍ଟା କରିବ। ଆପଣ ADA କୁ ବନ୍ଦ କରି ପୁଣି ଖୋଲିପାରିବେ ମଧ୍ୟ। | ADA tries again in {length}. You can also quit ADA and open it again. | `part.again` |
| ଆଜିର Sarvam limit ସରିଗଲା | Today's Sarvam limit is reached | `calls.title` |
| ଆଜି {count}ଟି call ହେଲା। ADA କାଲି ପର୍ଯ୍ୟନ୍ତ AI ବିନା କାମ କରିବ। | That was {count} calls. ADA goes on without AI until tomorrow. | `calls.text` |
| ଆପଣ Settings ରେ limit ବଦଳାଇପାରିବେ। | You can change the limit in Settings. | `calls.change` |
| {task} ଏବେ ବି ବାକି ଅଛି। | {task} is still left. | `say.left` |
| ଆଜି {what} {length} ହୋଇଗଲା | {length} of {what} today | `limit.title` |
| ଆପଣଙ୍କ limit {length}। | Your limit is {length}. | `limit.detail` |
| {task} ପାଇଁ {time}-ରେ ବନ୍ଦ କରନ୍ତୁ | Stop at {time} for {task} | `stop.title` |
| ତା'ପରେ ଏଥିପାଇଁ ଯଥେଷ୍ଟ ସମୟ ରହିବ ନାହିଁ। | After that, there isn't enough free time for it. | `stop.detail` |
| {task} ପାଇଁ ଆଉ extra ସମୟ ନାହିଁ | No spare time left for {task} | `spare.title` |
| ଏହାକୁ ଘୁଞ୍ଚାଇଲେ: {changes} | If you move it: {changes} | `spare.move` |
| ଏହାକୁ ଅନ୍ୟ ଦିନକୁ ଘୁଞ୍ଚାଇ ହେବ ନାହିଁ। | It can't move to a later day. | `spare.cant` |
| ଏବେ ଆରମ୍ଭ କରନ୍ତୁ | Start now | `start_now` |
| ଆଉ {count} ମିନିଟ | {count} more minutes | `more_minutes` |
| Task ଘୁଞ୍ଚାନ୍ତୁ | Move the task | `move_task` |
| ଆଜି ନୁହେଁ | Not today | `not_today` |
| ଆଜି ପାଇଁ {what} ଯଥେଷ୍ଟ | Enough {what} for today | `cover.title` |
| “{button}” ଦିନକୁ ଦୁଇଥର କାମ କରେ। | “{button}” works twice a day. | `cover.twice` |
| Emergency unlock | Emergency unlock | `cover.unlock` |
| ଉତ୍ତର ଦିଅନ୍ତୁ | Reply | `talk.reply` |
| ମୁଁ ଶୁଣୁଛି | I'm listening | `talk.listening` |
| Microphone ଅତି ବେଶୀରେ {count} second on ରହେ। Recording save ହୁଏ ନାହିଁ। | The microphone is on for at most {count} seconds. The recording isn't saved. | `talk.mic` |
| ପଠାନ୍ତୁ | Send | `talk.send` |
| ବାତିଲ କରନ୍ତୁ | Cancel | `talk.cancel` |
| ଟିକେ ଭାବେ | Let me think | `talk.thinking` |
| ଆପଣ: {text} | You: {text} | `talk.you` |
| ଉତ୍ତର: {who} | Answer from {who} | `talk.by` |
| କଥା ହୁଅନ୍ତୁ | Talk | `talk.again` |
| ବନ୍ଦ କରନ୍ତୁ | Close | `talk.close` |
| Settings ଖୋଲନ୍ତୁ | Open Settings | `talk.settings` |
| ଏମିତି ଥାଉ | Leave it as it is | `talk.leave` |
| ମୁଁ କିଛି ଶୁଣି ପାରିଲି ନାହିଁ। କିଛି ବଦଳିନି। | I didn't hear any words. Nothing was changed. | `talk.nothing` |
| ମୁଁ ବୁଝି ପାରିଲି ନାହିଁ। କିଛି ବଦଳିନି। | I didn't get that. Nothing was changed. | `talk.unclear` |
| କଥା ହେବା ପାଇଁ ମୋତେ ଆପଣଙ୍କ Sarvam key ଦରକାର। Settings ରେ ଦେଇପାରିବେ। | I need your Sarvam key to talk. You can add it in Settings. | `talk.no_key` |
| ଏବେ Sarvam ପାଖରେ ପହଞ୍ଚି ପାରୁନି। କିଛି ବଦଳିନି। | I can't reach Sarvam right now. Nothing was changed. | `talk.offline` |
| ଆପଣ call ରେ ଅଛନ୍ତି, ତେଣୁ ମୁଁ ଶୁଣୁନି। | You're in a call, so I'm not listening. | `talk.call` |
| ମୁଁ microphone ବ୍ୟବହାର କରିପାରୁନି। Windows ର microphone settings ଦେଖନ୍ତୁ। | I can't use the microphone. Check the microphone settings of Windows. | `talk.no_mic` |
| ତାହା ହେଲା ନାହିଁ, ତେଣୁ କିଛି ବଦଳିନି। | That didn't work, so nothing was changed. | `talk.refused` |
| {task} ଆରମ୍ଭ କରନ୍ତୁ | Start {task} | `talk.start_task` |
| {task} {length} ପରେ ପୁଣି | {task} again in {length} | `talk.snooze` |
| {task} କୁ {time} କୁ ନିଅନ୍ତୁ | Move {task} to {time} | `talk.move` |
| {task} କୁ ପରେ କୌଣସି ଦିନକୁ ନିଅନ୍ତୁ | Move {task} to a later day | `talk.later` |
| {task} ସରିଗଲା | {task} is done | `talk.done` |
| {task} କାଢ଼ି ଦିଅନ୍ତୁ | Drop {task} | `talk.drop_task` |
| {task} ଯୋଡ଼ନ୍ତୁ | Add {task} | `talk.add_task` |
| ପଢ଼ା ଆରମ୍ଭ କରନ୍ତୁ | Start studying | `talk.start_study` |
| ପଢ଼ା ବନ୍ଦ କରନ୍ତୁ | Stop studying | `talk.stop_study` |
| Study | Study | `type.study` |
| Work | Work | `type.work` |
| Social | Social | `type.social` |
| Chat | Chat | `type.chat` |
| Music | Music | `type.music` |
| Games | Games | `type.games` |
| Movies | Movies | `type.movies` |
| Other | Other | `type.other` |
| {count} ମିନିଟ | {count} minute | `minutes_one` |
| {count} ମିନିଟ | {count} minutes | `minutes_many` |
| {count} ଘଣ୍ଟା | {count} hour | `hours_one` |
| {count} ଘଣ୍ଟା | {count} hours | `hours_many` |
| କାଲି | tomorrow | `tomorrow` |
| ଗତକାଲି | yesterday | `yesterday` |
| ସୋମବାର | Mon | `mon` |
| ମଙ୍ଗଳବାର | Tue | `tue` |
| ବୁଧବାର | Wed | `wed` |
| ଗୁରୁବାର | Thu | `thu` |
| ଶୁକ୍ରବାର | Fri | `fri` |
| ଶନିବାର | Sat | `sat` |
| ରବିବାର | Sun | `sun` |
