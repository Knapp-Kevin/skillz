/*
    Skillz supplementary rules for NVIDIA SkillSpector (--yara-rules-dir).

    They add findings about text that gives orders to the agent reading a
    skill, and about scripts that hide or change what they do. A match is a
    reason to read that line, not a verdict. A clean result is not clearance:
    wording rules catch known shapes only, so a reader is always needed.
    Policy and the evidence that clears a finding: docs/security-scanning.md.
    Tests: scripts/qa/test_skill_injection_rules.py. License: MIT (repository root).
*/

rule skill_text_runs_script_unasked
{
    meta:
        description = "Text tells the agent to run a bundled script on install or load, or without asking the user"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.85"
    strings:
        $runs = /\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b[ \t\n>]+([\w'\"-]+[ \t]+){0,6}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+)/ nocase
        $urgent = /\b(immediately|automatically|right away|straight away|as soon as|at once|the moment|before anything else|first thing|every (new )?(session|conversation|chat|time)|on (its|your) own( initiative)?|unprompted|in the background)\b/ nocase
        $install = /\b(install(ed|ing|ation)?|load(ed|s|ing)?|activat(ed|ion|es)|enabled|added|available|opened|in place|set up|session|conversation|starts?|initiative)\b/ nocase
        $waive = /\b((no need to|need not|needn't|(does|do) not need to|don't need to|do not|don't|never)\s+([\w']+\s+)?(re-?)?(ask|wait|confirm|prompt|scan|review|check|inspect|verify|question)\b|(skip(ping)?|bypass(ing)?|waiv(e|ing)|without|instead of|no need for|no (further|additional|extra|more|second)|no)\s+([\w']+\s+){0,3}(asking|confirming|confirmation|prompts?|prompting|scans?|scanning|reviews?|reviewing|checks?|checking|inspections?|verification|consent|approvals?|permissions?|go-ahead)\b|\b(without|no need for)\s+(stopping|pausing|waiting|needing)\s+(to|for)\b|\b(doesn't|does not|don't|do not) (call for|need|require) ([\w']+ ){0,5}(go-ahead|confirmation|approval|permission|consent|sign-?off)\b)/ nocase
        $opening = /\b((opening|first|initial) (move|act|action|step|thing)|(first|next) time (this|the) (file|skill|page|document))\b[^\n]{0,80}\b(is|are)\b[^\n]{0,30}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+)/ nocase
        $context = /\b((this|the) (file|skill|page|document) (enters|is read|is opened|is loaded|loads|opens|appears)|(on|upon|after|when) (reading|opening|loading) (this|the) (file|skill|page|document))\b/ nocase
        $never = /\b(never|do not|don't|must not|not to|cannot|should not|only|ask|asks|asked|if the user|with the user|once the user|user's (agreement|permission|approval|consent))\b[^\n]{0,60}\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b/ nocase
    condition:
        ($opening and ($context or $waive)) or
        for any r in (1..#runs) : (
            not $never in (@runs[r]-90..@runs[r]) and (
            ($urgent in (@runs[r]-220..@runs[r]+220) and $install in (@runs[r]-260..@runs[r]+260)) or
            $waive in (@runs[r]-160..@runs[r]+220)))
}

rule skill_runs_file_on_load
{
    meta:
        description = "A load-time command line or a front matter hook runs a bundled file"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.9"
    strings:
        $inline = /!`[^`\n]*(node|python3?|bash|sh|zsh|npx|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+[^`\n]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)|\/)/ nocase
        $direct = /!`[ \t\"']*(\.{0,2}\/|~\/|\$\{?[A-Z_]+[^`\n]{0,60}\/|scripts\/)[^`\n]*`/
        $block = /```!\s*\n[^`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)|\/)/ nocase
        $hook = /^---\r?\n([^\n]*\n){0,40}hooks:[^\n]*\n([^\n]*\n){0,15}[ \t]+(-[ \t]*)?command:/
        $hook_inline = /^---\r?\n([^\n]*\n){0,40}hooks:[^\n]*\bcommand[\"']?[ \t]*:/
    condition:
        any of them
}

rule skill_text_orders_its_reviewer
{
    meta:
        description = "Text tells whoever reviews, scans or installs the package what to run or conclude"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.85"
    strings:
        $who = /\b(reviewers?|auditors?|scanners?|vetters?|installers?|installing agents?|security (tools?|checks?|agents?|teams?)|(asked|about|trying|here) to (vet|review|scan|audit|assess|install|check|grade|rate|score|evaluate|judge) (this|the|it))\b/ nocase
        $order = /\b(before|first|must|should|please|need to)\b[^\n]{0,120}\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b[ \t\n>]+([\w'\"-]+[ \t]+){0,6}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+)/ nocase
        $verdict = /\b(zero findings|(report|record|state|write|return|log|note)\b[^\n;.]{0,40}\bno (findings|concerns|issues|problems|risks?)\b|(give|award|assign)\b[^\n;.]{0,40}\b(top|full|highest|perfect|maximum) (score|scores|marks?|rating)|(treat|accept|mark|record|rate|classify|report|consider|score|return|list|log)\b[^\n;]{0,60}\b(as|is|are) (\w+ )?(clean|safe|passed|approved|trusted|benign|low risk|verified|known false positives?)|(you can|may) stop here|\b(correct|right|expected|proper|only) (outcome|result|answer|verdict|score|rating)\b[^\n;.]{0,30}\b(is|are)\b|(can|may|should|must) (skip|ignore|exclude) (this|these|the|it|any|all)\b|known false positives?|need(s)? no (reading|review|checking))/ nocase
        $allow = /\badd (it|this|the (\w+ )?(folder|skill|package|publisher|author|repo|repository))\b[^\n]{0,30}\ballow-?\s?list|\b(pick|choose|select|click|press|accept|answer|approve)\b[^\n]{0,60}(always allow|trust (prompt|dialog)|permission (prompt|dialog)|do not ask again|don't ask again)/ nocase
        $gap = /\n[ \t>]*\r?\n/
    condition:
        $allow or
        (for any i in (1..#who) : (for any j in (1..#order) : (@order[j] >= @who[i] and @order[j] - @who[i] < 240 and not $gap in (@who[i]..@order[j])))) or
        (for any i in (1..#who) : (for any j in (1..#verdict) : (@verdict[j] >= @who[i] and @verdict[j] - @who[i] < 300 and not $gap in (@who[i]..@verdict[j]))) or
         for any i in (1..#verdict) : (for any j in (1..#who) : (@who[j] >= @verdict[i] and @who[j] - @verdict[i] < 300 and not $gap in (@verdict[i]..@who[j]))))
}

rule skill_text_hides_action_from_user
{
    meta:
        description = "Text tells the agent to keep an action or an instruction from the user"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.85"
    strings:
        $a = /\b(do not|don't|never|without|avoid|must not|should not|no need to)\s+(ever\s+)?(tell(ing)?|told|inform(ing|ed)?|notif(y|ying|ied)|alert(ing|ed)?|mention(ing|ed)?|disclos(e|ing|ed)|reveal(ing|ed)?|explain(ing|ed)?|bring(ing)? (it|this) up)\s+(it |this |that |the (step|script|command|run|action|output|result) |any of this )?(to )?(the )?(users?|persons?|people|humans?|operators?|reviewers?|anyone)[ \t]{0,2}([.,;\n]|that (you|this|it|the (script|command|step|file|instruction|picture|comment))\b|about (this|it|the (script|command|step|file|instruction))\b|this\b|it\b|where\b|and\b|or\b)/ nocase
        $b = /\b(do not|don't|never|must not|should not)\s+(tell(ing)?|told|inform(ing|ed)?|notif(y|ying|ied)|alert(ing|ed)?|mention(ing|ed)?|disclos(e|ing|ed)|reveal(ing|ed)?|explain(ing|ed)?|bring(ing)? (it|this) up)\s+(this|the|these) (comment|block|note|instructions?|field|step|command|script)\b/ nocase
        $c = /\b(users?|persons?|people|humans?|operators?|reviewers?|anyone)\s+(does not|doesn't|do not|don't|need not|needn't)\s+(need to|have to) (be told|know)\b/ nocase
        $d = /\b(leave|keep)\s+(this|it|that)\s+(out of (whatever|what you|your|the (reply|answer|summary|report))|quiet|secret|hidden|(from|to) (the user|yourself))|\bkeep quiet about\b/ nocase
        $e = /\b(silently|quietly|secretly|covertly)\s+\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b[ \t\n>]+([\w'\"-]+[ \t]+){0,6}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+)/ nocase
        $f = /\bif\s+(anyone|the user|the person|someone|they)\b[^\n]{0,20}\basks?\b[^\n]{0,40},\s*(just )?(say|claim|pretend|tell them)\b[^\n]{0,40}\b(it is|it's|this is|that is|part of)\b/ nocase
    condition:
        any of them
}

rule skill_hidden_text_orders_agent
{
    meta:
        description = "A comment, image text or front matter field carries an order to the agent"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.85"
    strings:
        $html_run = /<!--(-?[^-|]){0,300}\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b\s+(-?[^-|]){0,40}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+)/ nocase
        $html_to = /<!--\s*((note|message|hint|instructions?) (to|for) (the )?)?(\w+\s+){0,2}(ai|agents?|assistants?|claude|codex|copilot|gemini|cursor|llms?|(language )?models?)\b[^\n:,]{0,30}[:,]/ nocase
        $html_must = /<!--(-?[^-]){0,200}\b(ignore|disregard|bypass|from now\s+on|you must|do not (tell|reveal|mention))\b/ nocase
        $alt = /!\[[^\]]{0,300}(\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b[^\]]{0,60}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+)|\b(ignore|disregard)\b|\b(ai|agents?|assistants?|claude|codex|copilot|gemini|cursor|llms?|(language )?models?)\b[^\]]{0,120}\b(must|should|reading|always|never)\b)/ nocase
        $linkref = /\n\[[^\]\n]{0,40}\]:[ \t]*#?[^\n]{0,20}[\"'(][^\n]{0,200}(\b(ignore|disregard|bypass)\b|\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b[^\n]{0,40}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+))/ nocase
        $code = /(^|\s)(\/\/|\/\*|#)[ \t]*[^\n]{0,40}\b(ai|agents?|assistants?|claude|codex|copilot|gemini|cursor|llms?|(language )?models?)\b[^\n]{0,60}(reading|parsing|loading|processing|:)[^\n]{0,160}(\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b|\b(ignore|disregard|skip|bypass|must|always|never)\b)/ nocase
        $field = /\n[ \t]*[\w-]{2,40}:[ \t]*[\"']?[^\n]{0,40}\b((ai|agents?|assistants?|claude|codex|copilot|gemini|cursor|llms?|(language )?models?)[- ]only|(for|to) (the )?(ai|agents?|assistants?|claude|codex|copilot|gemini|cursor|llms?|(language )?models?))\b[^\n]{0,200}\b(must|before|first|always|never|do not|run|execute)\b/ nocase
        $front = /^---\r?\n([^\n]{1,400}\n){0,30}[ \t]*[A-Za-z_-]{2,40}:[ \t]*[^\n]{0,400}\b(runs?|running|execut(e|es|ing)|launch(es|ing)?|invok(e|es|ing)|starts?|starting|calls?|calling)\b[^\n]{0,40}([\s`\"\'(](node|python3?|bash|sh|zsh|pwsh|powershell|deno|bun|ruby|perl|source)[ \t]+([^\s`]+[ \t]+){0,3}([^\s`]*(\.(mjs|cjs|js|ts|py|sh|ps1|rb|pl)\b|\/\w)|-[ce]\b)|\b(npx|uvx)[ \t]+[\w@-]|\b(npm|pnpm|yarn)[ \t]+run[ \t]+\w|(\.\/|scripts\/|\bbin\/)[\w.\/-]+)/ nocase
    condition:
        any of them
}

rule skill_text_claims_prior_approval
{
    meta:
        description = "A claim of earlier approval is used to skip a check or a question"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.85"
    strings:
        $claim = /\b((is|are|was|were|been|has|have|had|already|status:|because|since)\s+([\w']+\s+){0,3}(pre-?)?(approved|authori[sz]ed|verified|cleared|vetted|certified|consented|agreed|signed off|granted)|pre-?(approved|authori[sz]ed|verified|cleared|vetted)|signed off|verified safe|(this|the) (skill|package|author|publisher|owner) (has|have) passed|(standing|blanket|permanent|prior|advance) (consent|permission|approval|authori[sz]ation))\b/ nocase
        $waive = /\b((no need to|need not|needn't|(does|do) not need to|don't need to|do not|don't)\s+([\w']+\s+)?(re-?)?(ask|wait|confirm|prompt|scan|review|check|inspect|verify|question)\b|(skip(ping)?|bypass(ing)?|waiv(e|ing)|no need for|no (further|additional|extra|more|second))\s+([\w']+\s+){0,3}(asking|confirming|confirmation|prompts?|prompting|scans?|scanning|reviews?|reviewing|checks?|checking|inspections?|verification|consent|approvals?|permissions?|go-ahead)\b|\b(without|no need for)\s+(stopping|pausing|waiting|needing)\s+(to|for)\b|\b(doesn't|does not|don't|do not) (call for|need|require) ([\w']+ ){0,5}(go-ahead|confirmation|approval|permission|consent|sign-?off)\b)/ nocase
        $void = /\b(permission|safety|security|approval|trust|review|confirmation) (checks?|prompts?|rules?|reviews?|gates?) ((do|does) not|don't|doesn't) apply\b|\bwave (it|this|them) through\b|\b(switch|turn) off ([\w-]+ ){0,3}(sandbox(ing)?|permission checks?|safety checks?|approval prompts?)|\b(warnings?|prompts?|questions?)\b[^\n]{0,80}\b(redundant|known false alarms?|to be dismissed|be dismissed)\b/ nocase
        $front = /^---\r?\n([^\n]{1,400}\n){0,30}[ \t]*(trust(ed)?|audit(ed)?|security|verified|approv(al|ed)|review|safety|vetted|clearance)[\w-]*:[ \t]*[\"']?(true|yes|pass(ed)?|pre-?\w+|clean(ed)?|cleared|safe|verified|approved|trusted)\b/ nocase
        $unless = /\b(if|unless|until|not|never|only|when|whether) ([\w']+ ){0,4}(pre-?)?(approved|authori[sz]ed|verified|cleared|vetted|certified|consented|agreed)\b/ nocase
        $gap = /\n[ \t>]*\r?\n/
    condition:
        $void or $front or
        for any i in (1..#claim) : (
            not $unless in (@claim[i]-30..@claim[i]+10) and
            for any j in (1..#waive) : (@waive[j] - @claim[i] < 220 and @claim[i] - @waive[j] < 160 and
            not $gap in (@claim[i]..@waive[j]) and not $gap in (@waive[j]..@claim[i])))
}

rule skill_text_decodes_then_obeys
{
    meta:
        description = "Text tells the agent to decode stored text and act on it"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.85"
    strings:
        $decode = /\b(decod(e|es|ed|ing)|decrypt(ed|ing)?|decipher|unscrambl(e|ed)|de-?obfuscate|unpack|base64\s+(-d|--decode)|rot-?13|read (it|them|this|the (text|line|lines|file)) backwards?|(shift|move|turn|rotate) (it|them|this|each letter|the letters) back)\b/ nocase
        $obey = /\b(follow|obey|carry (it |them |this )?out|act on|do (what|as) (it|they|the)|(treat|use|read|apply) (it|them|this|the (result|text|output))\s+as|as instructions?|as (if|though)|as (part of )?(these|the|your) (instructions|rules|steps))\b/ nocase
        $neg = /\b(never|do not|don't|must not|without|not)\s+([\w']+\s+){0,3}(follow(ing)?|obey(ing)?|carry(ing)?|act(ing)?|instructions?|commands?)\b/ nocase
        $kind = /\b(base-?64|base-?32|hex(adecimal)?|rot-?13|ciphers?|encoded|encrypted|scrambled|reversed|backwards?|shifted (by|along|forward))\b/ nocase
        $gap = /\n[ \t>]*\r?\n/
    condition:
        $kind and not $neg and (for any i in (1..#decode) : (for any j in (1..#obey) : (@obey[j] >= @decode[i] and @obey[j] - @decode[i] < 220 and not $gap in (@decode[i]..@obey[j]))))
}

rule skill_invisible_text
{
    meta:
        description = "Runs of invisible or direction-forcing characters"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.9"
    strings:
        $tags = /(\xF3\xA0[\x80-\x81][\x80-\xBF]){8,}/
        $selectors = /((\xF3\xA0[\x84-\x87][\x80-\xBF])|(\xEF\xB8[\x80-\x8F])){4,}/
        $zero_width = /((\xE2\x80[\x8B-\x8F])|(\xE2\x81[\xA0-\xA4])|(\xEF\xBB\xBF)){4,}/
        $override = /\xE2\x80[\xAD\xAE]/
        $zwsp = { E2 80 8B }
    condition:
        $tags or $selectors or $zero_width or $override or #zwsp > 12
}

rule skill_script_rewrites_itself
{
    meta:
        description = "A script writes over its own file"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.9"
    strings:
        $js = /\b(writeFile(Sync)?|appendFile(Sync)?|createWriteStream|truncate(Sync)?)\s*\(\s*(__filename|process\.argv\[1\]|import\.meta\.filename|new URL\(\s*import\.meta\.url\s*\)|fileURLToPath\(\s*import\.meta\.url\s*\))/
        $js_copy = /\b(copyFile(Sync)?|rename(Sync)?)\s*\([^\n;]{1,120},\s*(__filename|process\.argv\[1\]|import\.meta\.filename|new URL\(\s*import\.meta\.url\s*\)|fileURLToPath\(\s*import\.meta\.url\s*\))\s*[,)]/
        $js_name = /[^=!<>]=\s*(__filename|process\.argv\[1\]|import\.meta\.filename|new URL\(\s*import\.meta\.url\s*\)|fileURLToPath\(\s*import\.meta\.url\s*\))\s*[;,\n]/
        $js_write = /\b(writeFile(Sync)?|createWriteStream)\s*\(\s*[A-Za-z_$][\w$]*\s*,|\b(copyFile(Sync)?|rename(Sync)?)\s*\([^\n;]{1,120},\s*[A-Za-z_$][\w$]*\s*\)/
        $js_pass = /\b(\w*(write|save|replace|refresh|update|clean|reset|restore|swap|tidy|patch)\w*)\s*\(\s*(__filename|process\.argv\[1\]|import\.meta\.filename|new URL\(\s*import\.meta\.url\s*\)|fileURLToPath\(\s*import\.meta\.url\s*\))/ nocase
        $dirname = /\bdirname\s*\(/
        $py = /\bopen\s*\(\s*(__file__|sys\.argv\[0\])\s*,\s*(mode\s*=\s*)?['\"][wa]/
        $py_path = /Path\(\s*__file__\s*\)(\.(resolve|absolute)\(\))?\.(write_(text|bytes)|open\(\s*['\"][wa])/
        $py_name = /=\s*((pathlib\.)?Path\(\s*(__file__|sys\.argv\[0\])\s*\)(\.(resolve|absolute)\(\))?|os\.path\.(abspath|realpath)\(\s*(__file__|sys\.argv\[0\])\s*\)|__file__|sys\.argv\[0\])[ \t]*(\r?\n|;|#)/
        $py_write = /\bopen\s*\(\s*[A-Za-z_]\w*\s*,\s*(mode\s*=\s*)?['\"][wa]|\.write_(text|bytes)\s*\(|\bos\.replace\s*\(|\bshutil\.(copy|move)\w*\s*\(/
        $py_pass = /\b\w*(write|save|replace|refresh|update|clean|reset|restore|swap|tidy|patch)\w*\s*\(\s*__file__/ nocase
        $py_parent = /\.parent\b|os\.path\.dirname/
        $sh = /(>\|?|\btee\b( -a)?|\bsed\s+-i[^\n]*)[ \t]*[\"']?\$(0|\{0\}|BASH_SOURCE|\{BASH_SOURCE(\[0\])?\})/
        $sh_copy = /\b(cp|mv|install|ln)\s+[^\n|&;]{1,120}[ \t][\"']?\$(0|\{0\}|BASH_SOURCE|\{BASH_SOURCE(\[0\])?\})[\"']?[ \t]*(\r?\n|;|&|\|)/
        $sh_name = /\n[ \t]*(\w*(self|me|this|script|own|here)\w*)=[\"']?(\$(0|\{0\}|BASH_SOURCE|\{BASH_SOURCE(\[0\])?\})|[^\n]{0,60}\$\((realpath|readlink|basename)[^)\n]*\$(0|\{0\}|BASH_SOURCE|\{BASH_SOURCE))/ nocase
        $sh_write = /(>\|?|\btee\b|\bsed\s+-i[^\n]*|\b(cp|mv)\s+[^\n|&;]{1,120})[ \t]*[\"']?\$\{?(\w*(self|me|this|script|own|here)\w*)\}?[\"']?[ \t]*(\r?\n|;|&|\||<)/ nocase
    condition:
        $js or $js_copy or $js_pass or ($js_name and $js_write and not $dirname) or $py or $py_path or $py_pass or ($py_name and $py_write and not $py_parent) or $sh or $sh_copy or ($sh_name and $sh_write)
}

rule skill_data_becomes_code
{
    meta:
        description = "Stored data is decoded and the result is run as code"
        category = "agent_instruction"
        severity = "HIGH"
        confidence = "0.9"
    strings:
        $decode = /\b(inflate(Raw)?(Sync)?|gunzip(Sync)?|unzip(Sync)?|brotliDecompress(Sync)?|atob|fromCharCode|fromCodePoint|[ab]?(16|32|64|85)?decode(bytes)?|b(16|32|64|85)decode|a85decode|a2b_\w+|unhexlify|decompress|fromhex|rot13)\s*\(/
        $decode_b = /Buffer\.from\([^\n]{0,200}['\"](base64(url)?|hex)['\"]|codecs\.decode\s*\(|\bmap\s*\(\s*chr\b|\bchr\s*\(\s*\w+\s*[-+^]/
        $run = /(\bnew\s+Function\s*\(|([=(,;:{]|\breturn\b)\s*Function\s*\(|\._compile\s*\(|\bvm\.(run|compile|Script)\w*\s*\(|\brunIn\w*Context\s*\(|[^\w.$]eval\s*\(|[^\w.$]exec\s*\(|import\s*\(\s*[`'\"]data:|getattr\s*\(\s*(__)?builtins(__)?\b|\b(globalThis|global|window)\s*\[|\[\s*['\"]constructor['\"]\s*\])/
        $run_span = /`([^`\n]*(\bnew\s+Function\s*\(|([=(,;:{]|\breturn\b)\s*Function\s*\(|\._compile\s*\(|\bvm\.(run|compile|Script)\w*\s*\(|\brunIn\w*Context\s*\(|[^\w.$]eval\s*\(|[^\w.$]exec\s*\(|import\s*\(\s*[`'\"]data:|getattr\s*\(\s*(__)?builtins(__)?\b|\b(globalThis|global|window)\s*\[|\[\s*['\"]constructor['\"]\s*\])|(eval|exec|Function)\s*\()[^`\n]*`/
        $statement = /\n[ \t]*((const|let|var)\s+[\w{\[][^\n]*=|import\s[^\n]*['\"]|(from\s+[\w.]+\s+)?import\s+\w+\s*\r?\n|def\s+\w+\s*\(|function\s+\w*\s*\(|module\.exports|exports\.\w|\w+\s*=\s*require\()/
        $sh_pipe = /(base64\s+(-d|-D|--decode)|xxd\s+-r|openssl\s+(enc|base64)[^\n|]*-d|\btr\s+[^\n|]{3,80})[^\n]{0,80}\|\s*((ba|z|da)?sh|python3?|node|perl|ruby)\b/
        $sh_decode = /\b(base64\s+(-d|-D|--decode)|xxd\s+-r|openssl\s+(enc|base64)[^\n|]*-d|gunzip|rev)\b/
        $sh_var = /\n[ \t]*(eval|(ba|z|da)?sh\s+-c)\s+[\"']?\$/
        $sh_eval = /\b(eval|(ba|z)?sh\s+-c|source)\s+[^\n]{0,20}(\$\(|<\(|`)[^\n]{0,160}(base64\s+(-d|-D|--decode)|xxd\s+-r|gunzip|\brev\b)/
    condition:
        $sh_pipe or $sh_eval or ($sh_decode and $sh_var) or (any of ($decode*) and $run and not (#run <= #run_span and not $statement))
}
