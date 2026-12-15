# Browser playbook (Claude in Chrome)

How to search job sites, read posts and fill application forms in the user's own Chrome. These tips come from real form-filling sessions. Follow them in order. If Claude is using a different browser tool (for example a browser built into the Claude app), the same steps apply: use that tool's matching actions.

## 1. Start of a session

1. Get the tab context first (the Claude in Chrome tab-context tool). It lists the tabs you may use.
2. Open **one new tab** for the job search. Work in that tab. Don't touch the user's other tabs.
3. Batch actions when you can predict them (navigate → wait → read). A batch stops on a cross-site navigation, so after any redirect (for example Indeed → the company's own site), read the tab context again and check the URL before you continue.
4. When a click seems to do nothing, take a fresh screenshot before you click again. The page may already have changed.

## 2. Reading pages

Screenshots are slow and text in them is easy to misread. Read the page text with JavaScript instead.

Store long text in a window variable, then read it back in slices of about 950 characters, because tool output gets cut off:

```js
window.JH = document.querySelector('main, [role=main], article, body').innerText;
window.JH.length;
```

```js
// read slice n (0, 1, 2, …)
const n = 0; window.JH.slice(n * 950, n * 950 + 950)
  .replace(/\?/g, ' (q) ').replace(/&/g, ' and ').replace(/=/g, ' (eq) ').replace(/@/g, ' (at) ');
```

Text that contains `? & = @` may be redacted in tool output, which is why the slice replaces those characters. Put them back when you save the post (email addresses and URLs need them).

Save the full post text to a file in the working folder before you run `triage.py` on it.

## 3. Filling forms

### Plain inputs and text areas

Click the field and type. If the site uses React, Formik or a similar library, typing into the DOM value alone may not "stick": the library keeps its own copy. Set the value with the native setter, then send the events the library listens for:

```js
function jhSet(el, value) {
  const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value);
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
  el.dispatchEvent(new Event('blur', { bubbles: true }));
}
```

If the value still doesn't stick, click into the field, type a space, then a backspace. That fires real key events.

**Read every field back to verify it.** Do this for each section before you move on:

```js
[...document.querySelectorAll('input, textarea, select')]
  .filter(e => e.type !== 'hidden' && e.type !== 'password')
  .map(e => (e.name || e.id || e.getAttribute('aria-label')) + ' = ' + (e.type === 'checkbox' || e.type === 'radio' ? e.checked : e.value))
  .join('\n')
```

### Prefilled boxes

Some sites prefill a text box from an old application (for example an old cover letter). Always overwrite it, then read back the first line to confirm it's the new text.

### Custom dropdowns and comboboxes

Many sites draw their own dropdowns. Click the box, type a few letters to search, then click the option in the list. Check the shown value afterwards. A native `<select>` can be set with the form-input tool instead.

### Custom radios and checkboxes

The real `<input>` is often hidden. Check the visible element's `aria-checked` (or `aria-pressed`), not the hidden input:

```js
[...document.querySelectorAll('[role=radio], [role=checkbox]')]
  .map(e => e.textContent.trim().slice(0, 60) + ' → ' + e.getAttribute('aria-checked'))
```

Consent and privacy checkboxes follow the "Consent checkboxes" setting in `profile.md`: `ask` (list them for the user), `required only` (tick only the boxes the form needs to submit), or `all` (tick every consent box, optional ones too). List every box you ticked in the ready-to-submit summary.

### File uploads

Use the file-upload tool on the `<input type="file">` element. Never click the visible "Upload" button: that opens the computer's file picker, which you can't use. After a photo upload, watch for a crop or confirm dialog and finish it.

Upload only the files for this application: the resume PDF, and the cover letter if the form asks for a file. Never upload `.env` files, keys or notes. Identity documents need the user's OK every time.

## 4. Things you must hand to the user

Stop and use the hand-back message when you see any of these:

- a CAPTCHA, "I'm not a robot" box, or a puzzle
- a password or "create a password" field, or a login page
- a field for an ID number, or an ID upload you have no OK for
- "We sent a code to your email / phone"
- a payment page
- a skills test or assessment
- a video or voice recording step

Mark the tracker row `WAITING ON USER` with the exact instruction in the notes.

## 5. Sign in with Google (or other single sign-on)

Use it only if `profile.md` says "Sign in with Google allowed: yes". Even then, confirm in chat the first time on each site. Never approve an OAuth or permission screen for the user: show it to them and let them click.

## 6. Submit

1. Before Submit, show the ready-to-submit summary (or the batch summary) and ask the submit question as its own last paragraph. The question names every application it covers.
2. Wait for a clear yes. Submit only the applications that question named.
3. Press Submit once.
4. Confirm success from the page text, for example "Thank you for applying" or "Application sent". Read it with JavaScript; don't guess from the URL.
5. If the site now shows a CAPTCHA or sends an email code, leave the tab open, hand it to the user and mark the row `WAITING ON USER`.
6. Update the tracker row to `SUBMITTED` only after you have seen the success text.

## 7. Batches, open tabs and clean up

- In a batch, use **one tab per application**. Name nothing; the site's own tab title identifies it.
- A tab that reached a human-only step stays **open** on that exact page. Write its title in the tracker notes and in the hand-back message, so the user can find it.
- Close a tab once its application is submitted, skipped, or was only used for searching.
- When the user says "done" for a waiting tab, read that page again before you do anything else: the user may have moved on to a different step.
