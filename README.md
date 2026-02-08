HashCrystal generates unique SVG snowflakes based on NixOS configuration hashes or basically any text.

To run it, just clone and then execute it like this:
```sh
./main.py -o snowflake.svg "<some_hash>"
```

The idea originates from all NixOS configurations being unique, just like snowflakes. So why not just generate a snowflake from your actual NixOS flake?

You can imagine it, like an identicon for your config. The goal was to create easily visual distinguishable snowflakes. As an example, you could use them to check if the hashes differ. Instead of reading a long hash and compare each character, you look at beautiful snowflakes.

Here is an example:
![Example Snowflake](example_snowflake.svg)

It's using MD5 hashing (128 bits) to amplify small changes in the input hash.
Each snowflake has rotational symmetry for easy visual distinction.

Most code is just vibe coded and I think there is enough room for improvement, but it's a good enough proof of concept.
