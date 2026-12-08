// cx_wpnicon: 1 second after each spawn, your weapon is swapped for iw5_cxicon_mp (the ACR 6.8 with its own
// HUD and kill icon, material hud_icon_cx_wpnicon)
main()
{
    precacheitem( "iw5_cxicon_mp" );
}

init()
{
    level thread cx_wpnicon_on_connect();
}

cx_wpnicon_on_connect()
{
    level endon( "game_ended" );
    for (;;)
    {
        level waittill( "connected", player );
        player thread cx_wpnicon_on_spawn();
    }
}

cx_wpnicon_on_spawn()
{
    self endon( "disconnect" );
    for (;;)
    {
        self waittill( "spawned_player" );
        if ( isdefined( self.pers["isBot"] ) && self.pers["isBot"] )
            continue;
        self thread cx_wpnicon_give();
    }
}

cx_wpnicon_give()
{
    self endon( "disconnect" );
    self endon( "death" );
    wait 1;
    w = self getcurrentweapon();
    if ( isdefined( w ) && w != "none" && w != "iw5_cxicon_mp" )
        self takeweapon( w );
    self giveweapon( "iw5_cxicon_mp" );
    self givemaxammo( "iw5_cxicon_mp" );
    self switchtoweapon( "iw5_cxicon_mp" );
}
