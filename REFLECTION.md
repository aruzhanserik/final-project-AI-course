# REFLECTION

*Florant: AI plant identification and care assistant. Zhanserik Aruzhan.*

## 1. How I worked with the agent

I used **Claude** (Anthropic) as my agentic coding tool. It read the course requirements and my
proposal, wrote a plan, created the files, ran the tests in its own workspace, and fixed the code
when I reported errors. My job was to decide what to build, run everything on my own laptop
(Windows, VS Code), test it with real photos, report the errors back, and check the results.

I wrote rules for the agent in `AGENTS.md`: keep secrets out of the code, write tests for every
change, never invent care facts or source links, and keep the code simple enough for me to explain.
These rules helped. For example, the agent did not make up website links for the care database.
It wrote the guide names and left the exact links as a task for a human.

## 2. How we split the work

The agent and I worked as a team, with different jobs.

**The agent:** wrote most of the code (the Flask app, the Gemini client, the retrieval logic,
the web page, the tests and the evaluation script) and the first drafts of the documents.

**Me:**
- chose the idea, the scope and the evaluation plan (in my proposal);
- set the rules for the agent in AGENTS.md;
- ran every version on my own laptop and tested it with real photos;
- found the real bugs (the timeout, the overloaded model, the retired model) and reported them;
- chose which model to use after testing them with `check_gemini.py`;
- ran the evaluation and checked the judge's scores by hand. I found a case where the judge
  was too generous (the ZZ plant in an office with no window);
- uploaded and managed the repository on GitHub.

The agent was fast at writing code, but it could not run the real app. Every real problem was found
because I ran and checked it.

## 3. Where the agent failed

1. **It could not test the real API.** Its workspace had no internet and no key, so all its tests
   used fake answers. Every real problem appeared only when I ran the app myself.
2. **Timeout on the first real run.** It sent full-size phone photos and waited only 60 seconds,
   so the first request failed. Fix: shrink photos in the browser and wait longer.
3. **Wrong model names twice.** Its first model (`gemini-flash-latest`) was overloaded (error 503),
   and its second suggestion (`gemini-2.5-flash`) is closed to new users (error 404). I found this with
   the small `check_gemini.py` script. After that, the agent added automatic backup models.
4. **It assumed things about my situation:** that I had a partner and that it could push to my GitHub.
   Neither was true, so we changed the plan to uploading through the GitHub website.
5. **The care facts are summaries, not checked line by line.** The agent was honest about this in
   DECISIONS.md, but it means a human still has to verify them against the source pages.

How I noticed: almost always by **running the app myself** and reading the error. Fake tests pass
even when the real API is broken, so real runs were the most important check.

## 4. What I would do differently

- **Run a real API call in the first hour**, before building everything around it.
- **Collect test photos early.** I planned an identification test on 30–50 photos but did not
  collect them in time, so my main evaluation is the care-advice evaluation. The script supports
  photos (`eval/labels.csv`), so this can be added easily.
- **Verify the care database earlier** and add exact source links.
- **Find a partner early.** Working alone meant I had to do both frontend and backend parts.
- **Smaller, more frequent commits**, instead of large uploads through the website.

## 5. What I think of the tools

**Helpful:** the agent was very fast. In one evening it built a working first version that I could
not have written alone in that time. It also explained every step in simple words, which was important
for me as a beginner, and it wrote tests without me asking each time.

**Limits:** the agent is confident even when it is wrong, especially about things that change
quickly, like model names and free limits. It cannot see my computer, so I had to be its "eyes".
And because it writes code so fast, there is a risk that I do not understand my own project. To
reduce this, I asked it to explain `rag.py` and `identify.py`, and I read them myself.

**Free vs paid:** I used Claude for coding and the free Gemini API inside the app. The free Gemini
tier was enough for development and evaluation, but its models change often and are sometimes overloaded,
which is why the app now tries backup models.

**Main lesson:** the agent can write the code, but I am responsible for checking that it really
works. The most useful things I did were running it for real, reading errors carefully, and
writing them down in DECISIONS.md.
