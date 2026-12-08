// cx_reskin: every player (bots too) wears the team's reskinned body, head and first-person hands.
//
// The models are our own copies of stock models, inside this mod's mod.ff under new names, with new materials and
// pictures (the stock models and pictures are not changed, so other players' mods and other models stay stock):
//   allies: mp_body_cx_reskin_allies + head_cx_reskin_allies, hands viewhands_cx_reskin_allies (Delta Force copies)
//   axis:   mp_body_cx_reskin_axis + head_cx_reskin_axis, hands viewhands_cx_reskin_axis (Spetsnaz LMG body copies)
// They are in mod.ff, so they load on every map. Team modes only: free-for-all (g_gametype dm) keeps the stock models.
//
// The script uses only constructs known to work in model scripts on the console. It does not read self.model with
// issubstr() or level.teambased: a script that did loaded and ran but never set a model (a script error in a release
// build ends the thread without a log line). There is no juggernaut check either (no stock field for it could be
// confirmed in the dumped scripts).
//
// How the stock scripts set a player's model (decompiled character script of mp_dome):
//   self setmodel( body ); self attach( head, "", 1 ); self.headmodel = head; self setviewmodel( hands );
// The class loadout calls detachall() before the team's character script runs. This script runs after both, in the
// same frame (waittillframeend), as model scripts known to work on the console do.

main()
{
    precachemodel( "mp_body_cx_reskin_allies" );
    precachemodel( "head_cx_reskin_allies" );
    precachemodel( "viewhands_cx_reskin_allies" );
    precachemodel( "mp_body_cx_reskin_axis" );
    precachemodel( "head_cx_reskin_axis" );
    precachemodel( "viewhands_cx_reskin_axis" );
}

init()
{
    level thread cx_reskin_connect();
}

cx_reskin_connect()
{
    for ( ;; )
    {
        level waittill( "connected", player );
        player thread cx_reskin_spawn();
        player thread cx_reskin_kit();
    }
}

cx_reskin_spawn()
{
    self endon( "disconnect" );

    for ( ;; )
    {
        self waittill( "spawned_player" );
        self thread cx_reskin_apply();
    }
}

cx_reskin_kit()
{
    self endon( "disconnect" );

    for ( ;; )
    {
        self waittill( "changed_kit" );
        self thread cx_reskin_apply();
    }
}

cx_reskin_apply()
{
    self endon( "disconnect" );
    self endon( "death" );

    waittillframeend;

    if ( !isalive( self ) )
        return;

    if ( getdvar( "g_gametype" ) == "dm" )
        return;

    if ( self.team == "allies" )
    {
        body = "mp_body_cx_reskin_allies";
        head = "head_cx_reskin_allies";
        hands = "viewhands_cx_reskin_allies";
    }
    else if ( self.team == "axis" )
    {
        body = "mp_body_cx_reskin_axis";
        head = "head_cx_reskin_axis";
        hands = "viewhands_cx_reskin_axis";
    }
    else
        return;

    // as model scripts known to work on the console: detachall, setmodel, attach the head, keep self.headmodel, setviewmodel. Our head is always
    // attached (the copied Delta and Spetsnaz bodies have no head of their own; a stock ghillie class has no head
    // model, so p11's "only if the class had a head" guard would leave our body headless there).
    self detachall();
    self setmodel( body );
    self attach( head, "", 1 );
    self.headmodel = head;
    self setviewmodel( hands );
}
