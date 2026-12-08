// cx_snow: snow on Dome. Sets a thick white fog, then starts the looping effect cx_snow/snow_dome once over
// the play area. Does nothing on other maps.
main()
{
    level._effect["cx_snow"] = loadfx( "cx_snow/snow_dome" );
}

init()
{
    if ( getdvar( "mapname" ) != "mp_dome" )
        return;
    level thread cx_snow_start();
    level thread cx_snow_on_connect();
}

cx_snow_start()
{
    wait 0.05;
    cx_snow_fog();
    level.cx_snow_fx = spawnfx( level._effect["cx_snow"], ( 200, 968, 250 ), ( 1, 0, 0 ), ( 0, 0, 1 ) );
    triggerfx( level.cx_snow_fx, -10 );
}

cx_snow_fog()
{
    setexpfog( 100, 900, 0.84, 0.87, 0.92, 0.8, 0 );
}

cx_snow_on_connect()
{
    for (;;)
    {
        level waittill( "connected", player );
        player thread cx_snow_on_spawn();
    }
}

cx_snow_on_spawn()
{
    self endon( "disconnect" );
    for (;;)
    {
        self waittill( "spawned_player" );
        if ( isdefined( self.pers["isBot"] ) && self.pers["isBot"] )
            continue;
        cx_snow_fog();
    }
}
