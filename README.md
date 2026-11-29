# Class connections

This branch represents the frontend React + Bootstrap user facing application. Members can search for their classes and see a list of other members in those classes, as well as the contact information for those members.

Don't feel like publicly sharing your class schedule? Opt out of sharing with the privacy tab after signing in with your Illinois email.

Feel like leaving a review to help out your underclassmen? Feel free to check out what your peers think of your classes and post your own thoughts in the feedback tab.

## Run

Setup the `.env` with the variables in `.env.example`. The important variables include `SUPABASE_ENDPOINT` plus `SUPABASE_PUBLIC_KEY`.
On Node 24.3+ (or 26+) run:  
```Bash
npm ci
npm run dev
```

## Database scripts

Included are the setup scripts for creating the Supabase database.

1. `supabase_scripts/01_schema.sql`: Sets up database schema
2. `supabase_scripts/02_permissions.sql`: Sets up RLS on supabase tables

If your database is partially configured, running the scripts will not destroy any of the data already present in your database.

## Google and keys

Follow the [official Google setup guide](https://supabase.com/docs/guides/auth/social-sign-in/auth-google) to setup Google login with Supabase and on Cloud Console.


## Tests

Run `npm run build`, `npm run lint`, and `node --test tests/*.test.mjs`. In an empty disposable PostgreSQL database, run `psql -v ON_ERROR_STOP=1 -d TEST_DATABASE -f tests/directory.sql`. This creates mock Supabase Auth, applies the actual scripts repeatedly, and tests public reads, preservation of rows/opt-outs/policies, Google-only visibility changes and denial of direct writes.
