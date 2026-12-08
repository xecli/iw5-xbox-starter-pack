// cx_fx: plays the effect cx_fx/column (written field by field, assets/fx/cx_fx/column.json) 200 units in
// front of you, 4 seconds after each spawn and then every 10 seconds while you are alive
main()
{
    level._effect["cx_fx_column"] = loadfx( "cx_fx/column" );
}

init()
{
    level thread cx_fx_on_connect();
}

cx_fx_on_connect()
{
    level endon( "game_ended" );
    for (;;)
    {
        level waittill( "connected", player );
        player thread cx_fx_on_spawn();
    }
}

cx_fx_on_spawn()
{
    self endon( "disconnect" );
    for (;;)
    {
        self waittill( "spawned_player" );
        if ( isdefined( self.pers["isBot"] ) && self.pers["isBot"] )
            continue;
        self thread cx_fx_column_loop();
    }
}

cx_fx_column_loop()
{
    self endon( "disconnect" );
    self endon( "death" );
    level endon( "game_ended" );
    wait 4;
    for (;;)
    {
        f = anglestoforward( ( 0, self.angles[1], 0 ) );
        playfx( level._effect["cx_fx_column"], self.origin + ( f[0] * 200, f[1] * 200, 0 ) );
        wait 10;
    }
}
