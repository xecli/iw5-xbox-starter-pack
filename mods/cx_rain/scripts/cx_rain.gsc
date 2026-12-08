// cx_rain: rain on Dome. Starts the looping effect cx_rain/rain_dome once over the play area, sets a grey
// fog, and plays small splashes at your feet while you stand outdoors. Does nothing on other maps.
main()
{
    level._effect["cx_rain"] = loadfx( "cx_rain/rain_dome" );
    level._effect["cx_rain_splash"] = loadfx( "cx_rain/splashes" );
}

init()
{
    if ( getdvar( "mapname" ) != "mp_dome" )
        return;
    level thread cx_rain_start();
    level thread cx_rain_on_connect();
}

cx_rain_start()
{
    wait 0.05;
    level.cx_rain_fx = spawnfx( level._effect["cx_rain"], ( 200, 968, 1300 ), ( 1, 0, 0 ), ( 0, 0, 1 ) );
    triggerfx( level.cx_rain_fx, -5 );
    cx_rain_fog();
}

cx_rain_fog()
{
    setexpfog( 250, 1600, 0.46, 0.48, 0.53, 0.65, 0 );
}

cx_rain_on_connect()
{
    for (;;)
    {
        level waittill( "connected", player );
        player thread cx_rain_on_spawn();
    }
}

cx_rain_on_spawn()
{
    self endon( "disconnect" );
    for (;;)
    {
        self waittill( "spawned_player" );
        if ( isdefined( self.pers["isBot"] ) && self.pers["isBot"] )
            continue;
        cx_rain_fog();
        self thread cx_rain_splashes();
    }
}

cx_rain_splashes()
{
    self notify( "cx_rain_splashes" );
    self endon( "cx_rain_splashes" );
    self endon( "disconnect" );
    self endon( "death" );
    level endon( "game_ended" );
    for (;;)
    {
        if ( self isonground() && bullettracepassed( self.origin + ( 0, 0, 72 ), self.origin + ( 0, 0, 2500 ), false, self ) )
            playfx( level._effect["cx_rain_splash"], self.origin, ( 1, 0, 0 ), ( 0, 0, 1 ) );
        wait 1;
    }
}
