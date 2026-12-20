import os
from datetime import datetime
from uuid import uuid4
from flask import request, redirect, render_template, abort, url_for

# Each practice includes the material needed and an observable finish line.
paths = {
    "Fitness": ("What would you like Lalit to help you with?", [
        "Set a goal · Write one activity you want to feel more comfortable doing.",
        "Check your setup · List your available space, equipment and time.",
        "Choose your pace · Mark a realistic movement or rest window on your calendar.",
        "Keep a training log · Record what you did and how it felt.",
        "Review your week · Identify one barrier and a question for Lalit."]),
    "Knowledge": ("What can you now explain in your own words?", [
        "Choose a question · Turn a chapter heading into a question.",
        "Read closely · Find one textbook passage and note its page.",
        "Recall · Close the book and write three points from memory.",
        "Apply · Solve one example and check the result against the source.",
        "Teach · Explain the idea in a minute and mark one gap to revisit."]),
    "Pleasure": ("Which moment would you happily repeat?", [
        "Make room · Reserve ten minutes for something you enjoy.",
        "Listen · Play a favourite song and notice one instrument.",
        "Create · Use a pen or phone to capture a colour, sound or phrase.",
        "Connect · Invite someone to share a favourite book or song.",
        "Remember · Describe one moment worth making time for again."]),
    "Exploration": ("What surprised you about a familiar place?", [
        "Pick a theme · Choose a street, language or planet to investigate.",
        "Map it · Mark three points of interest on a physical or online map.",
        "Plan · Estimate the time and cost of a visit or virtual tour.",
        "Look closely · Record three details from the visit or tour.",
        "Follow a lead · Save a source for one new question."]),
    "Fashion": ("What made this look feel like yours?", [
        "Define the occasion · Note the weather, dress code and comfort needs.",
        "Shop your wardrobe · Choose an existing piece as your starting point.",
        "Build a palette · Match two base colours and one accent.",
        "Try it on · Check comfort while sitting, walking and reaching.",
        "Archive · Save the combination and one alternative in Fashion Studio."]),
    "Adaptability": ("What could you change while keeping your goal?", [
        "Name a change · Describe one unexpected event without judging it.",
        "Find your choices · Write down two things you can still influence.",
        "Draft a fallback · Complete the sentence ‘If my plan changes, I can…’",
        "Experiment · Try a smaller version of the original task.",
        "Reflect · Compare the result with your expectation and choose a next step."])
}


def install_growth(app, connect, user, get_day, dashboard, now):
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS growth_library(
          path TEXT, step INTEGER, practice TEXT NOT NULL, PRIMARY KEY(path,step));
        CREATE TABLE IF NOT EXISTS growth_checks(
          uid BIGINT REFERENCES users(id), day TEXT, path TEXT, step INTEGER,
          PRIMARY KEY(uid,day,path,step), FOREIGN KEY(path,step) REFERENCES growth_library(path,step));
        CREATE TABLE IF NOT EXISTS growth_notes(
          uid BIGINT REFERENCES users(id), day TEXT, path TEXT, note TEXT, PRIMARY KEY(uid,day,path));
        CREATE TABLE IF NOT EXISTS growth_questions(
          id TEXT PRIMARY KEY, uid BIGINT REFERENCES users(id), asked TEXT, question TEXT, answer TEXT);
        CREATE TABLE IF NOT EXISTS growth_events(
          id TEXT PRIMARY KEY, path TEXT, title TEXT, starts TEXT, venue TEXT);
        CREATE TABLE IF NOT EXISTS growth_guests(
          event TEXT REFERENCES growth_events(id) ON DELETE CASCADE,
          uid BIGINT REFERENCES users(id), PRIMARY KEY(event,uid));
        """)
        for name, (_, items) in paths.items():
            for step, item in enumerate(items):
                db.execute("""INSERT INTO growth_library VALUES(?,?,?)
                    ON CONFLICT(path,step) DO UPDATE SET practice=excluded.practice""",
                           (name, step, item))

    @app.route('/progress', methods=['GET', 'POST'])
    def growth():
        uid = user()
        owner = os.getenv('GROWTH_OWNER_ID', '').strip()
        staff = owner == str(uid)
        path = request.args.get('path', 'Fitness')
        if path not in paths:
            abort(404)
        day = get_day()
        if not 1900 <= day.year <= 2100:
            abort(400)
        date = day.isoformat()
        stamp = now().strftime('%Y-%m-%dT%H:%M')
        f = request.form

        def field(key, limit=1000):
            value = f.get(key, '').strip()
            if not 0 < len(value) <= limit or '\x00' in value:
                abort(400)
            return value

        with connect() as db:
            run = db.execute
            if request.method == 'POST':
                action = f.get('action')
                key = (uid, date, path)
                if action in ('answer', 'host', 'cancel') and not staff:
                    abort(403)
                if action in ('check', 'undo'):
                    step = f.get('step', type=int)
                    if step not in range(len(paths[path][1])):
                        abort(400)
                    run('INSERT INTO growth_checks VALUES(?,?,?,?) ON CONFLICT DO NOTHING'
                        if action == 'check' else
                        'DELETE FROM growth_checks WHERE uid=? AND day=? AND path=? AND step=?',
                        (*key, step))
                elif action == 'note':
                    run('DELETE FROM growth_notes WHERE uid=? AND day=? AND path=?', key)
                    if f.get('note', '').strip():
                        run('INSERT INTO growth_notes VALUES(?,?,?,?)', (*key, field('note')))
                elif action == 'ask' and path == 'Fitness':
                    if not owner.isdigit() or not run('SELECT id FROM users WHERE id=?', (int(owner),)).fetchone():
                        abort(503)
                    run('INSERT INTO growth_questions VALUES(?,?,?,?,NULL)',
                        (uuid4().hex, uid, stamp, field('question')))
                elif action == 'answer':
                    run('UPDATE growth_questions SET answer=? WHERE id=?', (field('answer'), field('id')))
                elif action == 'host':
                    starts = field('starts', 16)
                    try:
                        parsed = datetime.strptime(starts, '%Y-%m-%dT%H:%M')
                    except ValueError:
                        abort(400)
                    if parsed.strftime('%Y-%m-%dT%H:%M') != starts or starts <= stamp:
                        abort(400, 'Choose a future date and time.')
                    run('INSERT INTO growth_events VALUES(?,?,?,?,?)',
                        (uuid4().hex, path, field('title', 90), starts, field('venue', 160)))
                elif action == 'cancel':
                    run('DELETE FROM growth_events WHERE id=?', (field('id'),))
                elif action == 'join':
                    run("""INSERT INTO growth_guests SELECT id,? FROM growth_events
                           WHERE id=? AND starts>? ON CONFLICT DO NOTHING""", (uid, field('id'), stamp))
                elif action == 'leave':
                    run('DELETE FROM growth_guests WHERE event=? AND uid=?', (field('id'), uid))
                else:
                    abort(400)
                anchor = 'practice' if action in ('check','undo','note') else (
                    'coach' if action in ('ask','answer') else 'meet')
                return redirect(url_for('growth', path=path, date=date, _anchor=anchor), 303)

            items = run('SELECT * FROM growth_library WHERE path=? ORDER BY step', (path,)).fetchall()
            checks = run('SELECT path,step FROM growth_checks WHERE uid=? AND day=?', (uid,date)).fetchall()
            done = {p: [r['step'] for r in checks if r['path']==p] for p in paths}
            note = run('SELECT note FROM growth_notes WHERE uid=? AND day=? AND path=?',
                       (uid,date,path)).fetchone()
            enabled = owner.isdigit() and run('SELECT id FROM users WHERE id=?', (int(owner),)).fetchone()
            questions = run("""SELECT * FROM growth_questions WHERE uid=? OR ?=1
                ORDER BY asked DESC""", (uid,int(staff))).fetchall() if path == 'Fitness' else []
            events = run("""SELECT e.*,
                (SELECT count(*) FROM growth_guests WHERE event=e.id) AS attending,
                (SELECT count(*) FROM growth_guests WHERE event=e.id AND uid=?) AS joined
                FROM growth_events e WHERE starts>? ORDER BY starts""", (uid,stamp)).fetchall()
        _, completed, planned, score, *_ = dashboard(day)
        return render_template('growth.html', **dict(paths=paths, path=path, date=date,
            items=items, done=done, note=note, staff=staff, enabled=enabled, questions=questions,
            events=events, completed=completed, planned=planned, score=score, stamp=stamp))
