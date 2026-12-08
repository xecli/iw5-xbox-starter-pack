// cx_popup: opens the menu cx_popup (ui_mp/scriptmenus/cx_popup.menu) once, 3 seconds after your first spawn
main()
{
    precachemenu( "cx_popup" );
}

init()
{
    level thread cx_popup_on_connect();
}

cx_popup_on_connect()
{
    level endon( "game_ended" );
    for (;;)
    {
        level waittill( "connected", player );
        player thread cx_popup_on_spawn();
    }
}

cx_popup_on_spawn()
{
    self endon( "disconnect" );
    for (;;)
    {
        self waittill( "spawned_player" );
        if ( isdefined( self.pers["isBot"] ) && self.pers["isBot"] )
            continue;
        if ( isdefined( self.pers["cx_popup_seen"] ) )
            continue;
        self.pers["cx_popup_seen"] = 1;
        wait 3;
        self openpopupmenu( "cx_popup" );
    }
}
