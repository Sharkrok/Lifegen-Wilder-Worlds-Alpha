"""Small, continuing relationships between the cats living in camp."""

import random

from .hearing_jurisdiction import current_group, shunned
from .services import optional_callback, rank


KEY = "camp_life"
WITNESSES = "ww_camp_story_witnesses"
KIND = "Camp life"
COMPETITIVE_SKILLS = ("HUNTER", "FIGHTER", "CLIMBER", "RUNNER", "TRACKER", "NAVIGATOR", "GUARDIAN", "STEALTH")

# Each sequence begins with a real encounter and develops according to both cats.
STORIES = {
    "company": (
        ("{a} offers to help {b} shake the old moss from their nest. They finish the bedding together.",
         "{a} offers to help with {b}'s bedding, but {b} prefers to finish it alone."),
        ("{b} brings a fresh bundle of moss over to {a}. ‘Your turn for a soft nest.’",
         "{a} asks whether {b} wants help with the bedding again. {b} curtly asks for some space."),
        ("{a} and {b} settle in the clearing after tending their nests. Their work has become a familiar time to catch up.",
         "{a} tries one last time to make conversation while {b} sorts their bedding. They part without making further plans."),
    ),
    "grooming": (
        ("{a} offers to help {b} smooth the fur between their ears. {b} settles comfortably beside them.",
         "{a} offers to help {b} with their tangled fur. {b} ducks away and tries to smooth it themselves."),
        ("{b} sits down beside {a} and begins licking a stubborn tuft of fur flat in return.",
         "{a} sits close to {b} again, but {b} shifts away before they can begin grooming."),
        ("{a} and {b} groom each other in a quiet corner of the clearing before settling down for a rest.",
         "{a} gives {b} some space and attends to their own fur. They rest separately."),
    ),
    "stories": (
        ("{a} pauses beside {b} to ask what camp was like when they were younger. {b} settles down to describe it.",
         "{a} asks {b} what camp was like when they were younger, but {b} asks to finish their rest first."),
        ("{a} returns to sit by {b}, curious about life in camp before they were born. {b} seems pleased by the interest.",
         "{a} tries to ask {b} more about the old camp. {b} says they would rather talk another day."),
        ("{b} beckons {a} over, remembering something else about camp in their youth. {a} settles down to listen.",
         "{a} passes by {b}'s resting place and offers a quiet greeting before leaving them in peace."),
    ),
    "rivalry": (
        ("{a} and {b} reach for the same sheltered spot. After an awkward pause, they decide to share it.",
         "{a} and {b} argue over a sheltered spot in the clearing. Neither is willing to give way."),
        ("{a} approaches {b} and offers to settle their earlier disagreement. {b} makes room beside them.",
         "{a} tries to talk to {b} about their dispute, but {b} is still unwilling to discuss it."),
        ("{b} notices {a} approaching the sheltered spot and deliberately leaves room this time.",
         "{a} and {b} agree to keep their distance after their disagreements. They choose separate places to rest."),
    ),
    "competition": (
        ("{a} catches {b} after their duties. ‘We’re both pretty good at {skill}. Want to see which of us has the edge?’ {b} agrees to a friendly challenge.",
         "{a} boasts about their {skill} in front of {b}. {b} tells them they have nothing to prove and turns away."),
        ("{a} and {b} meet again to practise {skill}. They show each other the small tricks they have picked up.",
         "{a} finds {b} practising {skill} and tries to show off. {b} says they would prefer to practise alone today."),
        ("{a} and {b} set aside a little time to test their {skill} against each other.",
         "{a} brings up their challenge again, but {b} tells them now is a bad time. They part without putting their skills to the test."),
        ("{a} and {b} catch up after their challenge. They talk about what they each found difficult and what they could try next time.",
         "The challenge comes up when {a} and {b} cross paths. The conversation turns prickly, and both go back to their duties."),
        ("{a} invites {b} to keep practising together from time to time. They agree that a little competition can make them both better at {skill}.",
         "{a} and {b} agree to leave their competition behind. Neither wants their usual duties to become a contest every time they see each other."),
    ),
    "mentor": (
        ("{a} asks {b} how to keep their balance during a pounce. Their mentor demonstrates with a small bundle of moss.",
         "{a} asks {b} about a difficult move. Their mentor gives a short explanation, and {a} comes away frustrated."),
        ("{a} finds {b} in the clearing to demonstrate what they have been practising. Their mentor watches closely and gives a word of encouragement.",
         "{a} tries the move again in front of {b}. Their mentor points out what is still wrong; {a} flattens their ears."),
        ("{b} asks {a} to keep practising the move until it feels natural. {a} seems pleased that their mentor remembered the effort.",
         "{b} and {a} speak briefly about their difficult practice. {a} wants a different explanation before trying again."),
    ),
    "herbs": (
        ("{a} asks {b} how to tell two similar dried leaves apart. {b} takes a moment to explain the difference.",
         "{a} asks {b} about two similar dried leaves, but their mentor is distracted and suggests looking again later."),
        ("{a} returns to {b} with two leaves from the herb store. Their mentor listens as they explain the differences.",
         "{a} tries to identify the dried leaves for {b}, who points out a detail {a} has overlooked."),
        ("{b} holds up one of the dried leaves to quiz {a}. Their apprentice remembers the distinguishing detail this time.",
         "{b} asks {a} about the dried leaves again. The two agree that some more practice is needed."),
    ),
    "peer": (
        ("{a} asks {b} for some advice about {skill}. {b} is happy to swap ideas about it.",
         "{a} asks {b} a question about {skill}, but {b} says they have other things on their mind."),
        ("{a} finds {b} again to talk about {skill}. {b} says, ‘{tip}’ {a} listens closely.",
         "{a} returns to ask {b} about {skill}. {b} tries to explain, but the two struggle to understand each other."),
        ("{a} catches {b} in the clearing and thanks them for taking the time to talk about {skill}.",
         "{a} and {b} talk briefly about {skill} and agree that they have different ways of approaching it."),
    ),
    "parent_kit": (
        ("{a} brings a little feather to {b}, insisting it is the biggest catch in the world. {b} listens to the whole story.",
         "{a} tries to show {b} a little feather. {b} tells them to put it away and returns to their own work."),
        ("{b} takes {a} around the nursery entrance and points out which cats are coming back from patrol. {a} has a question about every single one.",
         "{a} asks {b} to come and watch the returning patrol. {b} tells them to stop getting underpaw."),
        ("{a} searches the nursery for {b} after a bad dream. {b} makes room in the bedding and waits until {a} settles.",
         "{a} calls softly to {b} after a bad dream. {b} tells them to go back to sleep, and {a} curls up alone."),
    ),
    "former_mentor": (
        ("{a} and {b} pass a training spot they used to visit together. {b} asks if {a} remembers their first lesson there.",
         "{a} mentions their apprenticeship, but {b} has little interest in reliving it."),
        ("{b} suggests trying one of their old exercises. {a} shows how much easier it has become.",
         "{b} tries giving an old piece of advice. {a} politely points out that they have learned a different way since becoming a warrior."),
        ("{a} thanks {b} for the lesson that stuck with them. {b} seems quietly proud of their former apprentice.",
         "{a} and {b} part with mixed feelings about their time as apprentice and mentor."),
    ),
    "family": (
        ("{a} brushes a stray bit of moss from {b}'s fur, then settles beside their relative for a chat.",
         "{a} tries to settle beside {b}, but their relative shifts away and asks for peace and quiet."),
        ("{b} saves a warm place for {a} near the den entrance. They sit together while camp stirs around them.",
         "{a} returns to the den entrance hoping to sit with {b}. {b} would rather be alone today."),
        ("{b} spots {a} near their usual resting place and trots over to join them. The two seem comfortable in each other's company.",
         "{a} waves their tail to {b} from across the clearing, then settles elsewhere to give their relative room."),
    ),
    "mates": (
        ("{a} notices loose bedding at the edge of their nest. {b} helps tuck the moss back into place.",
         "{a} asks {b} to help with the nest. {b} brushes past and says they have other things to do."),
        ("{b} brings a fresh piece of bedding back to {a}. They work side by side, stopping now and then to talk.",
         "{b} brings up the unfinished nest. {a} seems tired of the subject and their mate falls quiet."),
        ("{a} and {b} finally settle into their fresh bedding together. For a little while the two leave the rest of the camp to itself.",
         "{a} and {b} finish arranging their bedding, but they settle down with an awkward stretch of silence between them."),
    ),
    "mate_company": (
        ("{a} finds {b} after their duties. Their mate makes room, glad to have a little time together.",
         "{a} tries to catch {b} after their duties, but their mate is preoccupied and asks to talk later."),
        ("{b} seeks out {a} in the clearing. They trade stories from the past week, laughing at the little things they've missed.",
         "{b} hopes to hear about {a}'s week, but their mate gives distracted answers. They part a little disappointed."),
        ("{a} settles next to {b} and grooms the fur behind their mate's ears. The two purr softly.",
         "{a} tries to settle beside {b}, who explains that they need some time alone."),
        ("{b} tells {a} that they appreciate the time they've been finding for one another. They agree to keep making room for it.",
         "{a} and {b} admit that lately they've struggled to make time for each other. They part with some things still unsaid."),
    ),
    "strained_mates": (
        ("{a} waits for {b} after their duties. They agree to talk about why their time together has felt difficult.",
         "{a} waits by the den until dusk. When {b} finally arrives, neither knows what to say."),
        ("{b} explains what has been bothering them. {a} listens, even when the words sting.",
         "{b} accuses {a} of treating every conversation like another duty. The argument carries into the clearing."),
        ("{a} and {b} try spending an evening together away from their usual routines. They remember what drew them together.",
         "{a} and {b} try to spend the evening together, but find themselves wishing to be elsewhere."),
        ("{b} asks if they can start again, one little kindness at a time. {a} agrees.",
         "{b} admits that the distance between them has become difficult to ignore. {a} has been feeling it too."),
    ),
    "healer_company": (
        ("{a} finds {b} sorting dried leaves and offers to take the crumbling ones out of the pile.",
         "{a} reaches for the wrong bundle. {b} snaps at them to leave the stores alone."),
        ("{b} sets aside the herbs for a moment. The two talk about a patient they were worried about.",
         "{a} asks for a break. {b} reminds them how much work remains, and the two return to their tasks in silence."),
        ("{a} brings {b} fresh moss for their nest after a long day. The two finally take a moment to rest.",
         "{b} goes to rest without speaking to {a}. They both seem worn down by the day."),
    ),
    "friendship": (
        ("{a} beckons {b} over to share a story. Their conversation draws a laugh from both cats.",
         "{a} notices {b} in the clearing and waves their tail, but {b} is distracted and doesn't stop."),
        ("{b} remembers a detail from their earlier conversation and seeks out {a} to ask about it.",
         "{a} tries to continue their conversation, but {b} doesn't remember what they had been talking about."),
        ("{a} and {b} find their usual place in the clearing and tell each other how their week has gone.",
         "{a} feels slighted when {b} turns down their invitation. {b} admits that they've had other things on their mind."),
        ("{b} makes a point of finding {a} to share a little time together before the evening duties.",
         "{b} tries to explain that they have been busy, but {a} is still hurt. The two agree to give each other some space."),
        ("{a} and {b} agree that they can count on one another even when their duties keep them apart.",
         "{a} and {b} settle their differences for now, though their friendship still feels strained."),
    ),
    "courtship": (
        ("{a} catches {b} after their duties and asks whether they'd like some company. {b} settles beside them.",
         "{a} asks {b} if they have time to sit together. {b} politely declines and returns to their duties."),
        ("{a} and {b} find each other again in the clearing. They exchange gentle compliments before parting.",
         "{a} offers {b} a compliment. {b} looks uncomfortable and changes the subject."),
        ("{a} quietly admits to {b} that their feelings have grown beyond friendship. {b} admits they feel the same way.",
         "{a} admits their feelings to {b}. {b} listens, but gently explains they aren't ready to return those feelings."),
        ("{a} and {b} find a quiet moment to talk about their budding relationship. Neither wants to rush the other.",
         "{a} and {b} try to talk again. They decide that a little space would be best for both of them."),
        ("{a} and {b} discuss where they want their relationship to go. They part feeling closer.",
         "{a} and {b} are unsure how they want their relationship to develop. They decide to take more time."),
    ),
    "nursery": (
        ("{a} bats a moss ball towards {b}, who scoops it back with an eager paw.",
         "{a} swats the moss ball away from {b}. Both kits protest that it is their turn."),
        ("{b} returns with a fresh moss ball and rolls it to {a}. Their game begins again.",
         "{a} tries to start another moss-ball game. {b} snatches the ball and the kits begin to squabble."),
        ("{a} and {b} send a moss ball rolling between two clumps of bedding and invent a new game together.",
         "{a} and {b} end up playing on opposite sides of the nursery after another quarrel over their moss ball."),
    ),
    "ambition": (
        ("{a} asks {b} how they can take on more responsibility. {b} stops to listen and offers some practical advice.",
         "{a} asks {b} for more responsibility. {b} says they need to see more patience and reliability first."),
        ("{a} catches up to {b} in the clearing and offers to help prepare supplies for the other cats. {b} accepts the help.",
         "{a} tries to impress {b} by offering help in the clearing. {b} explains that the work has already been taken care of."),
        ("{b} notices {a} collecting scattered bedding and thanks them for doing a small job without being asked.",
         "{a} asks {b} if their efforts have been noticed. {b} reminds them that trust takes time to earn."),
    ),
    "care": (
        ("{a} brings a clean bundle of moss to {b} and offers to make their resting place more comfortable.",
         "{a} offers to help {b} with their bedding, but {b} is uncomfortable and asks for quiet."),
        ("{a} returns to ask how {b} is feeling. They sit nearby while {b} rests.",
         "{a} comes to check on {b}, who says they need some time to themselves."),
        ("{b} thanks {a} for checking in on them. ‘I appreciated the company.’",
         "{a} stops by to say they are around if {b} needs anything. {b} gives a small nod without inviting them to stay."),
    ),
}


# The stage and outcome still come from STORIES. These variants describe the
# same encounter in the initiating cat's voice, or the other cat's refusal.
STORY_VOICES = {
    ("company", 0): (
        ("{a} quietly asks if {b} would appreciate a paw with their bedding. They settle beside each other to sort the moss.",
         "{a} notices {b} wrestling with a tangled clump of bedding and walks over. “Here, I'll hold that.” They finish the job together.",
         "{a} jokes that {b}'s nest looks as though a badger has slept in it. {b} laughs, and the two clear the scattered moss together."),
        ("{b} thanks {a} for offering to help with the bedding, though they'd rather finish the job in peace.",
         "{a} offers to help with {b}'s bedding. {b} shakes their head. “I've got it, thanks.”",
         "{b} flicks a pawful of moss at {a}. “Go on, I can manage my own nest.” {a} leaves them to it."),
    ),
    ("grooming", 0): (
        ("{a} sits beside {b} and gestures to a stubborn tuft of fur. {b} dips their head, grateful for the help.",
         "{a} notices a patch of matted fur that {b} cannot reach and offers to smooth it. {b} holds still.",
         "{a} declares that {b}'s unruly ear fur has finally defeated them. {b} snorts, then bows their head for a good grooming."),
        ("{b} draws away when {a} offers to help with their fur. They'd rather groom themselves for now.",
         "{a} offers to smooth {b}'s fur, but {b} gives a firm shake of their head and continues grooming alone.",
         "{b} dismisses {a}'s offer to groom them with a whisk of their tail. “It's meant to look like this.”"),
    ),
    ("family", 0): (
        ("{a} quietly asks {b} to stay a little longer. {b} settles close, letting them choose what to talk about.",
         "{a} invites {b} to share a mouse and asks how things have been going. {b} answers between mouthfuls.",
         "{a} nudges {b} with a nose. “You're not escaping until I've heard what mischief you've been up to.” They share a laugh."),
        ("{a} waits for {b} to make room. When they don't, {a} pads off without a word.",
         "{a} tries to sit beside {b}. “Later,” {b} says, already turning away.",
         "{a} tries to lighten the mood. {b} gives them a flat look and the joke dies unfinished."),
    ),
    ("friendship", 0): (
        ("{a} catches {b}'s eye and shyly gestures to a quiet spot. The two sit and talk while their Clanmates pass by.",
         "{a} calls {b} over to hear what happened earlier in the week. {b} settles nearby and listens with interest.",
         "{a} promises {b} a tale worth sitting down for. Before long, the two cats are laughing together."),
        ("{b} gives {a} an apologetic look when they beckon. “Another time, perhaps.” They head away.",
         "{a} asks {b} to sit and chat, but {b} tells them they're busy and continues on their way.",
         "{b} waves off {a}'s invitation with a quick quip about having enough to do already. They don't stop to talk."),
    ),
    ("friendship", 2): (
        ("{a} and {b} meet at their usual spot. {a} listens while {b} tells them about the week, then shares a little news of their own.",
         "{a} catches up with {b} in the clearing. They swap honest accounts of their week, pleased to have time to talk properly.",
         "{a} settles beside {b} and challenges them to tell the more ridiculous story from the week. Neither can quite keep a straight face."),
        ("{b} tells {a} softly that they've had too much on their mind to chat today. {a} moves away, disappointed.",
         "{a} asks whether {b} has time for their usual chat. {b} replies that they're occupied and leaves without stopping.",
         "{b} tries to make light of being unavailable, but {a} doesn't laugh. Their conversation ends before it really begins."),
    ),
    ("mate_company", 0): (
        ("{a} comes to find {b} after their duties and nudges them towards a quiet corner. Their mate leans against them contentedly.",
         "{a} tells {b} they're overdue for a little time together. {b} agrees, and they settle down side by side.",
         "{a} announces that {b} has finally earned a moment away from their very important duties. Their mate laughs and makes room beside them."),
        ("{b} quietly tells {a} that they've had a long day and would prefer to rest alone for a while.",
         "{a} comes to sit with {b}, but their mate tells them they have too much on their mind to talk just now.",
         "{b} gives {a} a tired little smile. “Another time, when I can keep my eyes open.” The two part."),
    ),
    ("mate_company", 2): (
        ("{a} rests their cheek against {b}'s shoulder. Their mate settles close, and they groom each other in a comfortable silence.",
         "{a} notices {b}'s ruffled fur and offers to straighten it. The two relax together, purring softly.",
         "{a} teases {b} about their ruffled ear fur and offers to fix it. {b} laughs and returns the grooming."),
        ("{b} asks for a quiet moment to themselves when {a} comes over. Their mate respects the request, though they seem a little disappointed.",
         "{a} tries to settle beside {b}, who makes it clear they would like some space. {a} moves away.",
         "{b} tries to joke about needing a moment to breathe, but {a} catches the tiredness in their voice and gives them room."),
    ),
    ("rivalry", 0): (
        ("{a} hesitates when {b} reaches the sheltered spot first. The two shift to make enough room for both of them.",
         "{a} and {b} eye the same sheltered spot. After a frank exchange, they agree there is room for two cats.",
         "{a} remarks that the spot is hardly worth going to war over. {b} reluctantly smiles and makes room."),
        ("{b} refuses to make room in the sheltered spot. {a} stalks away without another word.",
         "{a} and {b} exchange sharp words over who reached the sheltered spot first. Neither backs down.",
         "{b} makes a mocking remark when {a} asks for room. {a} retorts, and the argument quickly loses any trace of humour."),
    ),
    ("courtship", 0): (
        ("{a} asks {b} rather shyly if they'd like to sit somewhere quiet. {b} agrees, and they find a little time together.",
         "{a} approaches {b} after their duties and asks if they'd like company. {b} settles beside them.",
         "{a} makes an exaggerated offer to keep {b} company. {b} laughs and accepts."),
        ("{b} gently declines when {a} asks them to sit together. {a} gives a small nod and leaves them be.",
         "{a} asks {b} to sit with them. {b} answers honestly that they would prefer to be on their own right now.",
         "{b} smiles at {a}'s invitation, but tells them they have plans of their own for the rest of the day."),
    ),
    ("care", 0): (
        ("{a} brings a little fresh moss to {b} and quietly offers to make their nest more comfortable.",
         "{a} notices that {b}'s nest needs tending. They ask permission, then replace some of the old moss.",
         "{a} tells {b} they can't get used to such a lumpy nest and offers to freshen the bedding. {b} agrees."),
        ("{b} thanks {a} for coming to see them, but quietly asks to be left to rest.",
         "{a} offers to tend {b}'s bedding. {b} says they need to be left in peace for a while.",
         "{b} offers {a} a faint, tired smile but turns down their offer of company. {a} leaves them to rest."),
    ),
    ("nursery", 0): (
        ("{a} rolls a moss ball towards {b}. When {b} takes a turn, {a} brightens and moves closer to play.",
         "{a} calls {b} over for a moss-ball game. The two kits start batting it between their paws.",
         "{a} declares the moss ball a fearsome mouse. {b} joins the hunt, giggling as it rolls away."),
        ("{b} holds the moss ball close when {a} asks to play. {a} quietly retreats to the other side of the nest.",
         "{a} and {b} both insist it's their turn with the moss ball. Neither kit is ready to share.",
         "{a} playfully snatches the moss ball, but {b} doesn't find the joke funny. The kits begin to squabble."),
    ),
}


def private_words(kind, stage, first, second, warm):
    """Keep the answer consistent with the choice already made for this meeting."""
    from dialogue.voices import temperament

    a, b = first.name, second.name
    if kind == "courtship" and stage == 2:
        opening = {
            "quiet": f"{a} draws a line in the dirt. “I keep saving you a place beside me. I wish you’d stay.”",
            "blunt": f"“I’m in love with you, {b}.” {a} holds very still. “There. Now you know.”",
            "wry": f"“I’ve run out of excuses to walk you home,” {a} admits. “Would you settle for me being sweet on you?”",
        }.get(temperament(first), f"{a} touches noses with {b}. “I think I’ve wanted us to be more than friends for a while.”")
        answers = {
            "quiet": ("“Oh, good.” The words come out in a purr. “I was afraid to ask.”", "“I wish I could say it back.”"),
            "blunt": ("“Then come here, mouse-brain. I love you too.”", "“I care for you. I don’t want to be your mate.”"),
            "wry": ("“And here I was trying to think up a good excuse to see you tomorrow.”", "“I’d sooner face a badger than hurt you. But I don’t feel the same.”"),
        }
        reply = answers.get(temperament(second), ("“I was hoping you felt that way too.”", "“Can we stay friends? That’s all I want.”"))
        return f"{opening} {b} takes a breath. {reply[0 if warm else 1]}"
    if kind == "strained_mates" and stage in (1, 3):
        voice = temperament(second)
        if warm:
            return {
                "quiet": f"{b} looks down, then meets {a}’s eyes. “Can we try again? I miss being able to tell you things.”",
                "blunt": f"“I’m still upset,” {b} tells {a}. “But that doesn’t mean I want us to stay this way.”",
                "wry": f"“We’ve made a fine mess of this,” {b} murmurs. “Come on. Let’s talk before we do it again.”",
            }.get(voice, f"{b} presses a paw against {a}’s. “I still care. Let’s give each other a chance.”")
        return {
            "quiet": f"{b} barely looks up. “I don't know how to tell you this without hurting you.”",
            "blunt": f"“I’m tired of pretending everything is fine, {a}.” {b} turns away before the argument starts again.",
            "wry": f"{b} attempts a joke, then sighs. “Even I can't laugh this one off.”",
        }.get(voice, f"{b} tells {a} that the way things are between them keeps hurting. Neither finds an answer.")
    if kind in ("friendship", "family", "parent_kit") and stage > 0:
        if kind == "parent_kit":
            if warm:
                return {
                    "quiet": f"{b} settles beside {a} without a word until the little cat starts to purr.",
                    "blunt": f"“Come here, little mouse,” {b} says, drawing {a} close before asking what has been bothering them.",
                    "wry": f"{b} asks {a} whether their little adventure was worth all the fuss. They exchange a laugh.",
                }.get(temperament(second))
            return {
                "quiet": f"{a} waits for a word of comfort from {b}. The silence makes the nursery feel much bigger.",
                "blunt": f"“That's enough for today,” {b} says when {a} seeks their attention again.",
                "wry": f"{b} tries to make light of {a}’s worries. {a} retreats into the bedding, feeling unheard.",
            }.get(temperament(second))
        if kind == "friendship" and stage in (2, 3):
            if warm:
                return {
                    "quiet": f"{b} saves a place for {a} away from the busiest part of the clearing. They talk until supper.",
                    "blunt": f"“It's been too long,” {b} tells {a}. “Come on, tell me what I've missed.”",
                    "wry": f"“Look who finally remembered I exist!” {b} tells {a}, making room beside them with a grin.",
                }.get(temperament(second))
            return {
                "quiet": f"{a} waits beside their usual spot. {b} passes by with little more than a nod.",
                "blunt": f"“You never seem to have time for me these days,” {a} tells {b}. Neither has a good answer.",
                "wry": f"{a} attempts a familiar joke. When {b} doesn't laugh, the words feel strangely heavy.",
            }.get(temperament(second))
    if kind in ("mates", "mate_company") and stage == 1:
        if warm:
            return {
                "quiet": f"{b} brings a tuft of moss over and rests a chin on {a}’s shoulder. “Tell me about your day. I missed you.”",
                "blunt": f"“Move your tail, {a}. I’ve been looking forward to sitting here all day.” {b} settles close enough for their pelts to brush.",
                "wry": f"“Horrible news,” {b} tells {a}. “You’ll have to put up with me for the whole evening.” {a} purrs.",
            }.get(temperament(second), f"{b} nudges a little moss behind {a}’s ears. “You always complain about that root. Better?”")
        if affinity(first, second)[1] < 10:
            return f"“I had to hear about your day from half the Clan,” {b} says. {a} looks away. “Would you have listened if I’d told you?”"
        return {
            "quiet": f"{b} waits for a pause in {a}’s story. “I wanted to tell you something, too.” By the time {a} turns, their mate has gone.",
            "blunt": f"“You promised we’d have tonight to ourselves.” {b} flicks a tail at {a}. “I’m tired of being the last thing you find time for.”",
            "wry": f"“Should I ask the deputy to put me on your schedule?” {b} tries to laugh. {a}’s ears flatten.",
        }.get(temperament(second), f"{a} starts padding away. “Just a little longer?” {b} asks, but their mate is already out of earshot.")


def story_text(kind, stage, first, second, warm, words):
    from dialogue.voices import temperament

    variants = STORY_VOICES.get((kind, stage))
    if variants is not None:
        speaker = first if warm else second
        index = {"quiet": 0, "blunt": 1, "wry": 2}.get(temperament(speaker))
        if index is not None:
            return variants[0 if warm else 1][index].format(**words)
    return STORIES[kind][stage][0 if warm else 1].format(**words)


def state(world):
    return world.setdefault(KEY, dict(schema=1, sequence=0, last_tick=None, threads=[], recent={}))


def valid(value):
    return (isinstance(value, dict) and value.get("schema") == 1
            and type(value.get("sequence")) is int and value["sequence"] >= 0
            and (value.get("last_tick") is None or type(value["last_tick"]) is int and value["last_tick"] >= 0)
            and isinstance(value.get("threads"), list) and isinstance(value.get("recent"), dict)
            and all(isinstance(key, str) and type(when) is int and when >= 0 for key, when in value["recent"].items())
            and all(isinstance(row, dict) and isinstance(row.get("kind"), str) and row["kind"] in STORIES
                    and all(isinstance(row.get(key), str) and row[key] for key in ("id", "first", "second", "group"))
                    and row["first"] != row["second"] and type(row.get("stage")) is int and 1 <= row["stage"] < len(STORIES[row["kind"]])
                    and (row["kind"] != "competition" or (row.get("skill") in COMPETITIVE_SKILLS
                         and row.get("winner") in (None, row["first"], row["second"])
                         and ("scores" not in row or isinstance(row["scores"], list) and len(row["scores"]) == 2
                              and all(type(score) is int for score in row["scores"]))))
                    and ("romance_accepted" not in row or type(row["romance_accepted"]) is bool)
                    and ("companion" not in row or isinstance(row["companion"], str)
                         and row["companion"] not in (row["first"], row["second"]))
                    and type(row.get("started")) is int and type(row.get("due")) is int and row["started"] < row["due"]
                    and type(row.get("warm")) is bool for row in value["threads"]))


def pair_key(first, second):
    return ":".join(sorted((str(first.ID), str(second.ID))))


def available(cat, owner, game, group, physical=None):
    from .recovery_moments import present, contagious

    return (cat is not None and not getattr(cat, "example", False) and cat.moons >= 1
            and current_group(cat, game.clan) == group
            and (present(cat, owner, game, physical=physical) if physical is not None else present(cat, owner, game))
            and not shunned(cat, group) and not contagious(cat)
            and (cat.history.beginning is None or isinstance(cat.history.beginning, dict)
                 and isinstance(cat.history.beginning.get("brook_life_events", []), list)))


def affinity(first, second):
    relationship = first.relationships.get(second.ID)
    if relationship is None:
        return 0, 0
    return relationship.like + relationship.trust, relationship.trust


def courtship_eligible(first, second):
    return (min(first.moons, second.moons) >= 14 and not first.mate and not second.mate
            and first.is_potential_mate(second) and second.is_potential_mate(first))


def attracted(first, second):
    edge = first.relationships.get(second.ID)
    return (edge is not None and getattr(edge, "romance", 0) >= 18 and edge.like >= 12
            and courtship_eligible(first, second))


def competition_skill(first, second):
    from .adult_learning import skills
    from dialogue.voices import voice

    if rank(first) != rank(second) or rank(first) not in ("warrior", "apprentice"):
        return None
    if not any("proud" in voice(cat.personality.trait) for cat in (first, second)):
        return None
    edges = (first.relationships.get(second.ID), second.relationships.get(first.ID))
    if any(edge is None or not getattr(edge, "log", ()) or edge.like + edge.trust < 8 for edge in edges):
        return None
    own, other = skills(first), skills(second)
    possible = [path for path in COMPETITIVE_SKILLS if path in own and path in other
                and abs(own[path].points - other[path].points) <= 7]
    return max(possible, key=lambda path: own[path].points + other[path].points, default=None)


def context(first, second):
    from .close_gifts import known_family
    from .early_training import training_age

    if first is second or first.dead or second.dead:
        return None
    if not training_age(first) and not training_age(second):
        return "nursery"
    if first.not_working() or second.not_working():
        if first.not_working() or first.moons < 12 or second.moons < 6:
            return None
        close = affinity(first, second)[0] >= 25 or known_family(first, second) or second.ID in first.mate
        return "care" if close else None
    if str(getattr(first, "mentor", "")) == second.ID and training_age(first):
        if rank(first) == "medicine cat apprentice" and rank(second) == "medicine cat":
            return "herbs"
        if rank(first) == "apprentice":
            return "mentor"
    if first.moons < 6 or second.moons < 6:
        if first.moons < 6 and known_family(first, second) and hasattr(first, "adoptive_parents"):
            from .litter_apprentices import named_parents
            if second.ID in named_parents(first):
                return "parent_kit"
        if 3 <= first.moons < 6 and rank(second) == "elder":
            return "stories"
        return "family" if known_family(first, second) else None
    if second.ID in first.mate and first.ID in second.mate:
        edges = (first.relationships.get(second.ID), second.relationships.get(first.ID))
        if all(edge is not None for edge in edges) and any(
            edge.romance <= 12 and (edge.trust <= 0 or edge.like <= 0) for edge in edges
        ):
            return "strained_mates"
        return "mate_company" if all(edge is not None and getattr(edge, "romance", 0) >= 20 for edge in edges) else "mates"
    if rank(first) == rank(second) == "medicine cat":
        return "healer_company"
    if (first.moons >= 12 and second.ID in getattr(first, "former_mentor", ())
            and affinity(first, second)[0] >= 15):
        return "former_mentor"
    if known_family(first, second):
        return "family"
    if attracted(first, second):
        return "courtship"
    if rank(second) in ("leader", "deputy") and rank(first) == "warrior" and str(first.personality.trait) in ("ambitious", "bold", "righteous", "strict", "leader-like", "responsible"):
        return "ambition"
    one, two = affinity(first, second)[0], affinity(second, first)[0]
    if min(one, two) < -18:
        return "rivalry"
    if competition_skill(first, second):
        return "competition"
    if one >= 10 and two >= 10:
        from .adult_learning import shared_expertise

        if shared_expertise(first, second):
            return "peer"
    if rank(second) == "elder" and first.moons < second.moons:
        return "stories"
    if min(one, two) >= 25:
        return "friendship" if min(one, two) >= 45 else "grooming"
    return "company"


def can_continue(kind, first, second, thread=None):
    if kind == "courtship":
        return courtship_eligible(first, second) and not first.not_working() and not second.not_working()
    if kind in ("mates", "mate_company", "strained_mates"):
        return context(first, second) in ("mates", "mate_company", "strained_mates")
    if kind == "competition":
        from .adult_learning import skills
        from .close_gifts import known_family

        path = (thread or {}).get("skill")
        return (path in COMPETITIVE_SKILLS and all(rank(cat) in ("warrior", "apprentice") for cat in (first, second))
                and all(path in skills(cat) and not cat.not_working() for cat in (first, second))
                and not known_family(first, second) and second.ID not in first.mate
                and first.ID != str(getattr(second, "mentor", None)) and second.ID != str(getattr(first, "mentor", None)))
    if kind == "peer":
        from .adult_learning import ADVICE, skills

        path = (thread or {}).get("skill")
        own, expertise = skills(first), skills(second)
        return (path in ADVICE and path in own and path in expertise
                and min(first.moons, second.moons) >= 12
                and all("apprentice" not in rank(cat) and not cat.not_working() for cat in (first, second))
                and (path != "HEALER" or rank(first) == rank(second) == "medicine cat"))
    if kind == "care":
        return not first.not_working()
    if kind in ("company", "rivalry", "grooming", "friendship"):
        return context(first, second) in ("company", "rivalry", "grooming", "friendship", "competition", "courtship")
    return context(first, second) == kind and not first.not_working() and not second.not_working()


def tone(first, second, kind, previous, rng, stage=0):
    from dialogue.voices import voice

    one, two = affinity(first, second)[0], affinity(second, first)[0]
    voices = [voice(cat.personality.trait) for cat in (first, second)]
    kind_traits = {"compassionate", "wise", "gentle"}
    brusque = {"abrasive", "reserved", "dark_minded", "proud"}
    chance = .64 + (one + two) / 450 + .07 * sum(bool(v & kind_traits) for v in voices) - .06 * sum(bool(v & brusque) for v in voices)
    if kind == "rivalry":
        chance -= .18
    if kind == "strained_mates":
        chance -= .20
    if kind == "parent_kit":
        chance += (affinity(first, second)[1] + affinity(second, first)[1]) / 200
        if voices[1] & {"compassionate", "gentle", "wise"}:
            chance += .10
    if kind == "competition":
        chance -= .08 * sum("proud" in v or "abrasive" in v for v in voices)
    if kind == "courtship":
        edge = second.relationships.get(first.ID)
        romance = getattr(edge, "romance", 0)
        if stage == 2 and (romance < 12 or getattr(edge, "trust", 0) < 10):
            return False
        chance += (romance - 20) / 115
    if previous is not None:
        chance += .11 if previous else -.10
    return rng.random() < max(.12, min(.94, chance))


def choose_pair(roster, book, tick, rng, used):
    from dialogue.voices import voice

    firsts = [cat for cat in roster if cat.ID not in used]
    active_pairs = {":".join(sorted((row["first"], row["second"]))) for row in book["threads"]}
    rng.shuffle(firsts)
    for first in firsts:
        options, weights = [], []
        for second in firsts:
            key = pair_key(first, second)
            if key in active_pairs or tick - book["recent"].get(key, -100) < 8:
                continue
            kind = context(first, second)
            if kind is None:
                continue
            options.append((first, second, kind))
            mutual = min(affinity(first, second)[0], affinity(second, first)[0])
            base = 1 if kind == "company" else 5 if kind == "courtship" else 4 if kind in ("competition", "friendship", "mate_company") else 3
            weight = base + max(0, mutual) / 35
            if mutual < 12 and any(voice(cat.personality.trait) & {"reserved", "shy"} for cat in (first, second)):
                weight *= .55
            weights.append(weight)
        if options:
            return rng.choices(options, weights=weights, k=1)[0]
    return None


# Each group in the clearing gets a different telling of the same story stage.
TRIO_SCENES = (
    (
        "{a} bats a burr away from {b}. It sticks to {c} instead. By the time they get it loose, all three have moss in their whiskers.",
        "{b} tries to sneak up on {a}. One glance at {c}’s twitching whiskers gives the game away.",
        "{c} flicks a scrap of moss into the air. {a} and {b} leap for it together and land in a heap.",
    ),
    (
        "{b} shows {a} and {c} how a squirrel doubles back round a trunk. The squirrel in this telling has remarkably fine whiskers.",
        "{c} is halfway through a story when {a} supplies the ending. “That’s how it happened last time,” {b} objects. “Let’s hear this one.”",
        "{a} imitates the call of a startled bird. {b} drops into a hunter’s crouch before noticing {c} shaking with laughter.",
    ),
    (
        "{a} starts to speak, then glances across the clearing. {b} and {c} move closer until their ears nearly touch.",
        "{b} grooms a stubborn tuft behind {a}’s ear while {c} talks. Now and then the grooming stops and all three go very still.",
        "{c} is unusually quiet. {a} leaves a space beside {b}, and after a while {c} slips into it.",
    ),
    (
        "{b} suggests meeting at the same time tomorrow. {a} and {c} are already arguing cheerfully over who gets the warmest spot.",
        "{a} asks {b} and {c} to save the end of the story for the next time all three can listen.",
        "{c} scratches three paw marks in the dust. “All three of us next time.” {a} and {b} each add a claw mark in agreement.",
    ),
    (
        "{b} and {c} sort the softest scraps of moss into three piles. {a} keeps sneaking extra tufts into the other two.",
        "{a} shows {c} how to weave a loose stem back into a nest. {b} curls up in it to test their work and promptly starts snoring.",
        "{c} pulls a twig out of the bedding. {a} catches one end, {b} grabs the other, and the den fills with muffled squeals.",
    ),
)
TRIO_TENSION = (
    "{a} starts a story. “I know,” {b} says, exchanging a glance with {c}. {a} lets the story trail off.",
    "{c} sits down between {a} and {b}. The conversation stops short. After a few awkward heartbeats, {c} gets up again.",
    "{a} and {c} keep laughing over a joke. When {b} asks what’s funny, neither seems willing to explain.",
)


def trio_scene(original, stage, warm, turn, a, b, c):
    if turn % 4 == 0:
        return original
    options = TRIO_SCENES[min(stage, len(TRIO_SCENES) - 1)] if warm else TRIO_TENSION
    return options[turn % 4 - 1].format(a=a, b=b, c=c)


def publish(game, native, thread, stage, first, second, warm, tick, viewer=None, factory=None, companion=None, *, trio_turn=0):
    from integration.quarter_moon.rewards import apply
    from .life_events import brook_record_life

    kind = thread["kind"]
    words = dict(a=first.name, b=second.name)
    practice = None
    competition = None
    if kind == "peer":
        from .adult_learning import ADVICE, skills
        from .lesson_progress import lesson_reward

        path = thread["skill"]
        words["skill"], words["tip"] = ADVICE[path]
        if stage == 1 and warm:
            practice = lesson_reward("Advice", first, second, skills(first)[path], rng=random.Random(tick),
                                     successful=True, max_experience=1, max_points=1)
    elif kind == "competition":
        from .adult_learning import ADVICE, skills
        from .lesson_progress import lesson_reward

        path = thread["skill"]
        words["skill"] = ADVICE[path][0]
        competition = dict(path=path, skill=words["skill"])
        if stage == 2 and warm:
            rng = random.Random(f'{thread["id"]}:{tick}:contest')
            competitors = (first, second)
            scores = [skills(cat)[path].points + rng.randint(0, 8) for cat in competitors]
            thread["scores"] = scores
            thread["winner"] = None if scores[0] == scores[1] else competitors[scores.index(max(scores))].ID
            competition["practice"] = {cat.ID: lesson_reward("Advice", cat, None, skills(cat)[path], rng=rng,
                                                           successful=True, max_experience=1, max_points=1)
                                       for cat in competitors}
        if "scores" in thread:
            competition.update(scores=thread["scores"], winner=thread.get("winner"))
    text = private_words(kind, stage, first, second, warm) or story_text(kind, stage, first, second, warm, words)
    if kind == "courtship":
        if stage == 2:
            thread["romance_accepted"] = warm
        elif stage >= 3 and not thread.get("romance_accepted"):
            if stage == 3:
                text = (f"{second.name} asks if {first.name} would still like to be friends. They spend a little time talking."
                        if warm else f"{first.name} gives {second.name} some room after their conversation.")
            else:
                text = (f"{first.name} and {second.name} share a comfortable moment in the clearing. They part as friends."
                        if warm else f"{first.name} and {second.name} exchange a brief greeting and go their separate ways.")
    elif kind == "competition" and stage == 2 and warm:
        winner = thread.get("winner")
        if winner is None:
            text += " Neither cat can claim a clear victory. They laugh at the tie."
        else:
            victor = first if winner == first.ID else second
            defeated = second if victor is first else first
            text += f" {victor.name} comes out ahead, and {defeated.name} asks how they managed it."
    elif kind == "competition" and stage == 3 and "scores" in thread:
        winner = thread.get("winner")
        if warm and winner is not None:
            victor = first if winner == first.ID else second
            defeated = second if victor is first else first
            text = f"{defeated.name} admits they've replayed the challenge in their mind. {victor.name} points out something {defeated.name} did well."
        elif not warm and winner is not None:
            defeated = second if winner == first.ID else first
            text = f"When the challenge comes up again, {defeated.name} looks uncomfortable and changes the subject."
    elif kind == "competition" and stage == 4 and warm and "scores" not in thread:
        text = f"{first.name} and {second.name} laugh about how they never found time for their challenge. They agree to try again when duties allow."
    elif stage == 2 and warm and not thread.get("warm") and kind in ("company", "grooming", "family", "mates"):
        text = f"{first.name} tentatively approaches {second.name} again. This time {second.name} settles beside them, and the two spend a little time together."
    elif kind == "rivalry" and stage == 1 and warm and thread.get("warm"):
        text = f"{first.name} finds {second.name} in the sheltered spot again. This time they settle beside each other without hesitation."
    elif kind == "mentor" and stage == 1 and warm:
        from dialogue.voices import voice

        style = voice(second.personality.trait)
        if "abrasive" in style or "disciplined" in style:
            text = f"{first.name} demonstrates their pounce for {second.name}. ‘Better. Keep your paws steady and try it once more.’"
        elif style & {"compassionate", "gentle", "wise"}:
            text = f"{first.name} demonstrates their pounce for {second.name}. ‘There you go! I can tell you’ve been practising.’"
    if kind in ("mentor", "herbs", "former_mentor") and stage == 1 and warm:
        from .adult_learning import ADVICE, skills
        from .lesson_progress import lesson_reward

        own, teacher = skills(first), skills(second)
        candidates = [path for path in own if path in ADVICE and path in teacher
                      and teacher[path].points > own[path].points
                      and own[path].points < own[path].point_range[1]]
        if kind == "herbs":
            candidates = [path for path in candidates if path == "HEALER"]
        if candidates:
            path = max(candidates, key=lambda item: teacher[item].points - own[item].points)
            words["skill"] = ADVICE[path][0]
            practice = lesson_reward("Advice", first, second, own[path], rng=random.Random(tick),
                                     successful=True, max_experience=1, max_points=1)
            text += f" {second.name} reminds {first.name} of a useful trick about {words['skill']}. {ADVICE[path][1]}"
    care_return = kind == "care" and stage > 0 and not second.not_working()
    if care_return:
        text = (f"{second.name} catches {first.name} in the clearing. “Thanks for checking on me while I was resting.” They seem glad to be back on their paws."
                if warm else f"{first.name} asks how {second.name} is managing back on their paws. {second.name} gives a brief answer and gets on with their duties.")
    cats = [first, second]
    if companion is not None:
        cats.append(companion)
        a, b, c = first.name, second.name, companion.name
        if kind == "mate_company":
            scenes = (
                f"{b} finds {a} sharing a mouse with {c}. All three make room for each other.",
                f"{c} catches {a} and {b} after patrol. They arrange a time to meet together when their duties are finished.",
                f"{a}, {b} and {c} find a sheltered spot and settle beside each other, glad to have a rare evening free.",
                f"{b} suggests keeping a place by the den for their little group. {a} and {c} agree to make time for it.",
            )
        else:
            scenes = (
                f"{c} rolls a moss ball between {a}’s paws. {b} pounces, misses and lands nose-first in the bedding.",
                f"{a} tells {b} and {c} about a mishap that happened during patrol. They trade stories until the clearing empties.",
                f"{c} joins {a} and {b} at their usual spot. The three share what has been weighing on them this week.",
                f"{a} has been looking forward to the evening with {b} and {c}. They decide to meet again after their next duties.",
                f"{b} brings some fresh moss over to {a} and {c}. The three friends spend the evening fixing their bedding and talking.",
            )
        text = scenes[min(stage, len(scenes)-1)] if warm else (
            f"{a}, {b} and {c} meet at their usual spot, but the conversation keeps leaving one cat out. "
            "Their company feels strained today."
        )
        if kind == "friendship" or not warm:
            text = trio_scene(text, stage, warm, trio_turn, a, b, c)
        for other in (first, second):
            for actor, target in ((other, companion), (companion, other)):
                edge = native.relation(actor, target)
                apply(game, edge, "like", 2 if warm else -1)
                apply(game, edge, "comfort", 1 if warm else -1)
                edge.log.append(text)
    if viewer is not None:
        cats.append(viewer)
    actors = [cat.ID for cat in cats if cat is not viewer]
    audience = [cat.ID for cat in cats]
    relations = []
    for source, target in ((first, second), (second, first)):
        relation = native.relation(source, target)
        relations.append(relation)
        if kind == "courtship":
            if stage == 2 and not warm:
                effects = (("romance", -3), ("comfort", -2)) if source is first else (("respect", 1),)
            elif warm:
                effects = (("like", 2), ("trust", 2), ("comfort", 1))
                if stage < 2 and (source is first or relation.romance > 0):
                    effects += (("romance", 3 if source is first else 2),)
                elif stage >= 2 and thread.get("romance_accepted"):
                    effects += (("romance", 5 if stage == 2 else 4),)
            else:
                effects = (("comfort", -1),)
        elif kind == "strained_mates":
            if warm:
                effects = (("romance", 2), ("trust", 2), ("comfort", 2))
            else:
                from dialogue.voices import voice
                traits = voice(source.personality.trait)
                effects = (("romance", -3), ("comfort", -2))
                if traits & {"abrasive", "proud", "dark_minded"}:
                    effects += (("trust", -2),)
        elif kind == "parent_kit":
            if warm:
                effects = (("like", 3), ("trust", 4), ("comfort", 3))
            elif source is first:
                effects = (("trust", -3), ("comfort", -3))
            else:
                effects = (("comfort", -1),)
        elif warm and kind == "healer_company":
            effects = (("respect", 3), ("trust", 2), ("comfort", 2))
        elif warm and kind == "mate_company":
            effects = (("romance", 3), ("comfort", 3), ("trust", 2))
        elif warm and kind == "friendship":
            effects = (("like", 3), ("trust", 3), ("comfort", 2))
        elif warm and kind == "competition":
            effects = (("like", 1), ("trust", 2), ("respect", 3 if stage == 2 else 2))
        elif warm:
            effects = (("like", 3), ("trust", 3), ("comfort", 2)) if source is first else (("like", 2), ("trust", 2), ("respect", 3 if kind in ("mentor", "herbs", "ambition") else 1))
        elif str(source.personality.trait) in ("patient", "calm", "compassionate", "thoughtful"):
            effects = (("comfort", -1),)
        else:
            effects = (("like", -2), ("comfort", -2 if source is first else -1))
        for field, amount in effects:
            apply(game, relation, field, amount)
    became_mates = False
    if (kind == "courtship" and stage == 4 and warm and thread.get("romance_accepted")
            and courtship_eligible(first, second)
            and all(relation.romance >= 30 and relation.trust >= 15 for relation in relations)):
        native.mate(first, second)
        became_mates = second.ID in first.mate and first.ID in second.mate
        if became_mates:
            text = f"{first.name} asks {second.name} to become their mate. {second.name} happily agrees."
    separated = False
    if (kind == "strained_mates" and stage == 3 and not warm and not thread.get("warm")
            and any(edge.romance <= 0 and edge.trust <= -15 for edge in relations)):
        native.breakup(first, second)
        separated = second.ID not in first.mate and first.ID not in second.mate
        if separated:
            text = f"{first.name} and {second.name} agree to spend their lives apart after trying to mend their bond."
    for relation in relations:
        relation.log.append(text)
    from .clan_relations import groups

    group = thread.get("group")
    residence = groups(game.clan).get(group, game.clan)
    notes = dict(tick=tick, ww_tick=tick, thread=thread["id"], topic=thread["kind"], stage=stage, warm=warm, actors=actors, group=group)
    if practice is not None:
        notes.update(teacher_id=second.ID, learner_ids=[first.ID], knowledge_learned=[words["skill"]], practice=practice)
    if competition is not None:
        notes["competition"] = competition
    if care_return:
        notes["care_return"] = True
    if kind == "courtship":
        notes.update(romance_accepted=thread.get("romance_accepted"), new_mates=became_mates)
    brook_record_life(cats, game.clan.age, residence.name, KIND, text, notes, thread["id"] + f":{stage}", observers=audience)
    if viewer is not None:
        if factory is None:
            from scripts.event_class import Single_Event as factory
        event = factory(text, ["misc", "relation"], audience)
        event._ww_event_unknown_fields = {WITNESSES: dict(actors=actors, witnesses=audience)}
        game.cur_events_list.append(event)
    if separated:
        notes["separated"] = True
        if current_group(game.clan.your_cat, game.clan) == group:
            from .event_records import camp_announcement
            if factory is None:
                from scripts.event_class import Single_Event as factory
            event = factory(f"{first.name} and {second.name} are no longer mates.", ["misc", "relation"], [first.ID, second.ID])
            camp_announcement(event, game, group, public=True)
            game.cur_events_list.append(event)
    if became_mates and current_group(game.clan.your_cat, game.clan) == group:
        from .social_residence import mate_notice

        if factory is None:
            from scripts.event_class import Single_Event as factory
        event = factory(f"{first.name} and {second.name} have become mates.", ["misc", "relation"], [first.ID, second.ID])
        mate_notice(event, first, second, game, group)
        game.cur_events_list.append(event)
    return notes


def advance_group(world, book, tick, owner, game, native, group, roster, threads, home, can_see, factory):
    player = game.clan.your_cat
    local = group == home
    seed = ":home-camp:" if local else f":foreign-camp:{group}:"
    rng = random.Random(world["save_id"] + seed + str(tick))
    possible = {cat.ID: cat for cat in roster}
    limit = 2 + min(2, max(0, (len(roster) - 12) // 15)) if local else 1
    thread_limit = limit * 2
    visible_limit = 2 if local and len(roster) >= 12 else 1
    used = set()
    results = []
    pending = []
    observed = 0
    if local and (book.get("story_game") or len(roster) >= 3 and can_see):
        from .story_circle import in_camp

        session = in_camp(world, book, tick, roster, group, native, game, player if can_see else None, factory)
        if session:
            used.update(session["actors"])
            results.append(session)
            observed += int(can_see)

    def perform(thread, first, second):
        nonlocal observed
        stage = thread["stage"]
        warm = tone(first, second, thread["kind"], thread.get("warm"), rng, stage)
        private = (thread["kind"] == "courtship" and stage >= 2) or thread["kind"] == "strained_mates"
        visible = (local and can_see and observed < visible_limit and (player.moons >= 6 or min(first.moons, second.moons) < 6)
                   and (thread["kind"] != "care" or stage > 0 and not second.not_working())
                   and not private and rng.random() < .65)
        viewer = player if visible else None
        companion = None
        kind = thread["kind"]
        def suitable(candidate):
            if (candidate is None or candidate.ID in used or candidate.ID in (first.ID, second.ID, player.ID)
                    or candidate.moons < 12 or candidate.not_working()):
                return False
            if kind == "mate_company":
                if candidate.ID not in first.mate or first.ID not in candidate.mate:
                    return False
            elif affinity(first, candidate)[0] < 35:
                return False
            return min(affinity(second, candidate)[0], affinity(candidate, second)[0]) >= 25

        if kind in ("mate_company", "friendship"):
            if "companion" in thread:
                candidate = possible.get(thread["companion"])
                if suitable(candidate):
                    companion = candidate
            elif warm and stage == 0:
                companion = next((candidate for candidate in roster if suitable(candidate)), None)
                if companion is not None:
                    thread["companion"] = companion.ID
            if companion is not None:
                used.add(companion.ID)
        extras = {"trio_turn": tick + len(results)} if companion is not None else {}
        result = publish(game, native, thread, stage, first, second, warm, tick, viewer, factory, companion, **extras)
        results.append(result)
        if result.get("new_mates") or result.get("separated"):
            from .neighbor_life import _event

            if result.get("separated"):
                _event(world, tick, "separation", [group], [first, second], f"{first.name} and {second.name} have separated.", public=True)
            else:
                _event(world, tick, "mates", [group], [first, second], f"{first.name} and {second.name} have become mates.", public=True)
        observed += int(visible)
        used.update((first.ID, second.ID))
        book["recent"][pair_key(first, second)] = tick
        thread.update(stage=thread["stage"] + 1, due=tick + rng.choice((1, 2)), warm=warm)
        if thread["stage"] < len(STORIES[thread["kind"]]) and not result.get("care_return"):
            pending.append(thread)

    for thread in sorted(threads, key=lambda row: (row["due"], row["id"])):
        if tick - thread["started"] > (16 if thread["kind"] in ("competition", "courtship", "friendship", "mate_company", "strained_mates") else 7):
            continue
        first, second = possible.get(thread["first"]), possible.get(thread["second"])
        if not first or not second:
            if all((cat := owner.all_cats.get(ident)) is not None and not cat.dead and current_group(cat, game.clan) == group
                   for ident in (thread["first"], thread["second"])):
                pending.append(thread)
            continue
        if thread["kind"] == "competition" and any(cat.not_working() for cat in (first, second)):
            pending.append(thread)
            continue
        if not can_continue(thread["kind"], first, second, thread):
            continue
        if thread["due"] > tick or len(results) >= limit or first.ID in used or second.ID in used:
            pending.append(thread)
            continue
        perform(thread, first, second)
    while len(results) < limit and len(pending) < thread_limit and len(roster) - len(used) >= 2:
        selected = choose_pair(roster, {"threads": pending, "recent": book["recent"]}, tick, rng, used)
        if selected is None:
            break
        first, second, kind = selected
        book["sequence"] += 1
        thread = dict(id=f"{world['save_id']}:camp:{book['sequence']}", first=first.ID, second=second.ID, group=group,
                      kind=kind, stage=0, started=tick, due=tick)
        if kind == "peer":
            from .adult_learning import shared_expertise

            thread["skill"] = shared_expertise(first, second)
        elif kind == "competition":
            thread["skill"] = competition_skill(first, second)
        perform(thread, first, second)
    return pending, results


def advance(world, tick, owner, game, native, *, factory=None):
    player = game.clan.your_cat
    home = current_group(player, game.clan)
    book = state(world)
    if not valid(book) or book["last_tick"] is not None and book["last_tick"] >= tick:
        return []
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    rosters = {}
    for cat in owner.all_cats.values():
        group = current_group(cat, game.clan)
        if cat is not player and group is not None and available(cat, owner, game, group, physical):
            rosters.setdefault(group, []).append(cat)
    threads = {}
    for thread in book["threads"]:
        threads.setdefault(thread["group"], []).append(thread)
    can_see = bool(home and available(player, owner, game, home, physical) and not player.not_working())
    pending, results = [], []
    for group in sorted(rosters.keys() | threads.keys(), key=lambda group: (group != home, group)):
        roster = sorted(rosters.get(group, ()), key=lambda cat: str(cat.ID))
        continuing, contacts = advance_group(world, book, tick, owner, game, native, group, roster,
                                            threads.get(group, ()), home, can_see, factory)
        pending.extend(continuing)
        results.extend(contacts)
    book["threads"] = pending
    book["recent"] = {key: when for key, when in book["recent"].items() if tick - when < 12}
    book["last_tick"] = tick
    return results
