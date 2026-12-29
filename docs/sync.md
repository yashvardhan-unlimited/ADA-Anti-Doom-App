# The same tasks on two laptops

Add a task on laptop 1, and it is on laptop 2 about 10 seconds later, if ADA is open on both and they have internet. If laptop 2 is off, it gets the task when you open ADA there.

**The easy way:** open **Account** in ADA, make an account and sign in with it on each laptop. The same account works in [My ADA on the website](website.md).

**With a project of your own,** nobody else keeps your data. That is the rest of this page. ADA uses [Supabase](https://supabase.com) for it: an online database with a free plan.

## Once: make the project (about 10 minutes)

1. **Sign up** at https://supabase.com and click **New project**. Name: `ada`. Region: **South Asia (Mumbai)**. Plan: **Free**. Let it make a database password and keep that in a safe place. ADA never needs it.
2. **Make the tables.** In ADA, open **Account → Use a Supabase project of my own** and click **copy the setup text**. In Supabase, open **SQL Editor**, paste it and press **Run**. It should say "Success". Run it only once.
3. **Add yourself.** Open **Authentication → Users → Add user → Create new user**. Type your email and a **new** password that you use nowhere else. Leave **Auto Confirm User** on.
4. **Close the door.** Under **Authentication → Sign In / Providers**, turn off **Allow new users to sign up**. You are the only one who needs an account.
5. **Find two things** that ADA asks for. Click **Connect** at the top of the project; it shows both:
   - the **project address**, such as `https://abcdefgh.supabase.co`
   - the **publishable key**, `sb_publishable_...` (also under **Settings → API Keys**. If there is none yet, create it there)

**Never use the secret key** (`sb_secret_...` or `service_role`). It ignores every rule. ADA refuses it.

Supabase sometimes moves a page or gives it another name. Its search box finds them.

## On each laptop

1. Install the same version of ADA on both.
2. Open **Account → Use a Supabase project of my own**, fill in the address, the key, your email and your password, and press **Sign in**.
3. Do the same on the other laptop. **Start with the laptop that has your tasks.** On the second one, your name, language and other settings are replaced by those of the first, and the tasks of both are put together.

**Try it:** add a task on laptop 1, wait 10 seconds and look at laptop 2.

## What is shared

| On all your laptops | Only on its own laptop |
|---|---|
| Tasks with times, notes, links and ticks | Your Sarvam key |
| Goals and things to keep in mind | Screen time, study history and videos. Only today's totals go online, if you tick that |
| Name, language, voice, speed, emotion, free hours, scroll limit, lock length, theme | Recorded voices, the microphone, alarms, the robot |

The Shorts lock is separate too: a feed that is locked on laptop 1 isn't locked on laptop 2.

## Friends

The **Friends** page needs two more files in the same project, each run once in the SQL Editor: [accounts.sql](../backend/dashboard/accounts.sql), then [friends.sql](../backend/dashboard/friends.sql). Your friends must use the same project as you, so in a project of your own you are alone unless you add them there.

- **Two laptops with one account:** a minute that you studied on both counts once. Finished tasks count once too, and the scrolls of both are added up.
- **Without internet:** ADA sends the numbers later, for up to 7 days back.
- **Delete the online copy** and **Delete my account** delete Friends too. **Sign out** doesn't: your friends keep seeing the last numbers until the week ends.
- If Friends fails, the lock, the timetable and this sync go on without it.

**Tested so far:** `friends.sql` in a real Postgres database (PGlite), with a friend, a stranger and a blocked person, and three copies of ADA on one computer. **Not tested yet:** the real Supabase project, two real laptops, and two people pressing at exactly the same moment.

## If you change something on both

- **Two different tasks:** both changes count.
- **The same task:** what you did yourself counts more than what ADA moved. If you did both, the newest change counts.
- **Without internet:** ADA works as always and catches up later.

## Good to know

- **A free project is paused after about a week without use.** Open it in Supabase and click **Resume**, within a year. Your laptops keep everything meanwhile.
- **Sign out** stops it on one laptop and deletes nothing. **Delete the online copy** empties the project, and both laptops keep their own data.
- **"Delete my data"** in ADA only deletes that laptop's data. Press **Delete the online copy** first if that should go too.
- Your password isn't saved. The sign-in is kept in Windows Credential Manager.
- The data is encrypted on its way and on Supabase's disks, but not from Supabase itself.

**Tested so far:** two copies of ADA on one computer, with this setup text in a real Postgres database and a stand-in for Supabase's sign-in. One laptop has also used a real Supabase project. **Not tested yet:** two real laptops.
