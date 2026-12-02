	function fdr(){
		var a,b;
		a="width=1009,height=760,scrollbars=yes,titlebar=no,menubar=yes,resizable=yes";
//		b="http://www.federnuoto.it/finlombardia/feder/nuoto/menu.asp#A";
//		b="http://www.federnuoto.it/discipline/master/circuito-supermaster.html";
		b="https://www.federnuoto.it/home/master/circuito-supermaster/riepilogo-eventi.html"
		if ( nw ){ 
			if(nw.closed){
				nw=window.open(b,"media",a);
			} else {nw.focus();}
		} else { 
				nw=window.open(b,"media",a);
		}
//		nw.window.scrollTo(0,100);
	}

	function dese() {
	  y=screen.height-50;
	  var w2=window.open("des.asp","","width=800,height=700,scrollbars=yes");
	  w2.focus(); 
	}

	function npiu() {
	  y=screen.height-50;
	  var w2=window.open("nnw.asp","","width=800,height=700,scrollbars=yes");
	  w2.focus(); 
	}
	
	function w_ris(pagi){
	  var r_pagi="RISMANI/"+pagi;
	  var rw=open(r_pagi,"","width=800,scrollbars=yes,menubar=yes");
	  rw.focus(); 
	}

	function w_tab_2(pagi){
	  var r_pagi=pagi;
	  var nw=open(r_pagi,"","scrollbars=yes width=800");
	  nw.focus(); 
	}

	function sprt() {
	  y=screen.height-50;
	  var w2=window.open("nns.asp","","width=800,height=700,scrollbars=yes");
	  w2.focus(); 
	}
	
	function col() {
	  y=screen.height-50;
	  var w2=window.open("art.asp?8_023","","width=800,height=700,scrollbars=yes");
	  w2.focus(); 
	}
	
