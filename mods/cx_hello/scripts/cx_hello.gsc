// cx_hello: a small script mod for CodXe IW5 (Call of Duty: Modern Warfare 3, Xbox 360, title update 24).
// Written for the CodXe IW5 Starter Pack. Free to copy, change and reuse (see README.txt).
//
// This file becomes the script file scripts/cx_hello inside the mod's mod.ff (build.py). CodXe IW5 loads every
// script under scripts/ of a mod's mod.ff at each map start and calls its main() and then its init(). They are
// called again after a fast restart or a round switch.
//
// What it does: at your first spawn in a match, a white welcome line in the middle of the screen (iprintlnbold) and, in the
// message feed at the lower left (iprintln), the text of the dvar cx_hello_message.

main()
{
    // A dvar keeps its value until the game is closed: this sets the text only if no script set it before.
    setdvarifuninitialized( "cx_hello_message", "cx_hello: a script mod from mod.ff, built with OpenAssetTools" );
}

init()
{
    level thread cx_hello_on_connect();
}

cx_hello_on_connect()
{
    level endon( "game_ended" );

    for (;;)
    {
        level waittill( "connected", player );
        player thread cx_hello_on_spawn();
    }
}

cx_hello_on_spawn()
{
    self endon( "disconnect" );

    for (;;)
    {
        self waittill( "spawned_player" );

        // Bot Warfare marks its bots with pers["isBot"]: they get no message.
        if ( isdefined( self.pers["isBot"] ) && self.pers["isBot"] )
            continue;

        // pers[] lasts for the whole match, rounds included: the message is shown once per match.
        if ( isdefined( self.pers["cx_hello_seen"] ) )
            continue;

        self.pers["cx_hello_seen"] = 1;
        self iprintlnbold( "Hello " + self.name + ": cx_hello is running" );
        self iprintln( getdvar( "cx_hello_message" ) );
    }
}
