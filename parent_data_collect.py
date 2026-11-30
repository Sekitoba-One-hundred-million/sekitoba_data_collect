import json
import time
from tqdm import tqdm
from bs4 import BeautifulSoup

import SekitobaPsql as ps
import SekitobaLibrary as lib
import SekitobaDataManage as dm

def horce_data_collect( soup ):
    horce_data = []
    tr_tag = soup.findAll( "tr" )

    for i in range( 0, len( tr_tag ) ):
        td_tag = tr_tag[i].findAll( "td" )

        if 2 < len( td_tag ) and td_tag[3].get( "class" ) != None \
           and td_tag[3].get( "class" )[0] == "txt_right":
            data_list = []
            for r in range( 0, len( td_tag ) ):
                if r != 5 and r != 15 and r != 17 and r != 20 and ( r == 28 or r < 25 ):
                    data = lib.text_replace( td_tag[r].text )
    
                    if not r == 28:
                        data_list.append( data )
                    else:
                        try:
                            data_list.append( float( data ) )
                        except:
                            data_list.append( 0 )

            if len( data_list ) == 22:
                horce_data.append( data_list )

    return horce_data
    
def parent_id_get( soup ):
    result = {}
    index = 0
    parent_key_list = ["f", "ff", "fm", "m", "mf", "mm"]

    td_tag = soup.findAll( "td" )

    for td in td_tag:
        class_name = td.get( "class" )
        
        if not class_name == None and len( class_name ) == 1\
          and ( class_name[0] == "b_ml" or class_name[0] == "b_fml"):
            a = td.find( "a" )
            p_id = a.get( "href" ).split( "/" )[-2]
            result[parent_key_list[index]] = p_id
            index += 1

    return result

def main():
    #parent_id_get("https://db.netkeiba.com/horse/2023103748/")
    #return
    parent_id_data = dm.pickle_load( "parent_id_data.pickle" )

    race_data = ps.RaceData()
    race_horce_data = ps.RaceHorceData()
    horce_id_list = {}

    for race_id in tqdm( race_data.get_all_race_id() ):
        for horce_id in race_horce_data.get_horce_id( race_id ):
            if not horce_id in parent_id_data and not horce_id in horce_id_list:
                horce_id_list[horce_id] = horce_id

    driver = lib.driver_start()

    for horce_id in tqdm( horce_id_list ):
        try:
            int( horce_id )
        except:
            continue

        if horce_id in parent_id_data:
            continue
        
        url = "https://db.netkeiba.com/horse/" + horce_id

        while 1:
            driver, _ = lib.driver_request( driver, url )
            time.sleep( 1 )
            html = driver.page_source.encode('utf-8')
            soup = BeautifulSoup( html, "html.parser" )
            parent_id = parent_id_get(soup)

            if len( parent_id ) == 0:
                driver = lib.driver_restart( driver )
                continue
        
            parent_id_data[horce_id] = parent_id_get(soup)
            break

        if len( parent_id_data ) % 100 == 0:
            dm.pickle_upload( "parent_id_data.pickle", parent_id_data )
            
        #print( horce_id, parent_id_data[horce_id] )

    return
    dm.pickle_upload( "parent_id_data.pickle", parent_id_data )
    horce_data_storage = dm.pickle_load( "horce_data_storage.pickle" )
    url_list.clear()
    key_list.clear()
    
    for k in add_data.keys():
        f_id = parent_id_data[k]["father"]
        m_id = parent_id_data[k]["mother"]

        if not f_id in horce_data_storage:
            try:
                int( f_id )
                url_list.append( "https://db.netkeiba.com/horse/" + f_id )
                key_list.append( f_id )
            except:
                f_id = 0
                
            try:
                int( m_id )
                url_list.append( "https://db.netkeiba.com/horse/" + m_id )
                key_list.append( m_id )
            except:
                m_id = 0

    driver = lib.driver_start()
    driver = lib.login( driver )
    
    for i in range( 0, len( url_list ) ):
        horce_id = key_list[i]

        if horce_id in horce_data_storage:
            past_data = horce_data_storage[horce_id]

            if not len( past_data ) == 0:
                continue

        current_horce_data = []
        
        for r in range( 0, 2 ):
            try:
                driver, _ = lib.driver_request( driver, update_horce_url[horce_id] )
                time.sleep( 2 )
                html = driver.page_source.encode('utf-8')
                soup = BeautifulSoup( html, "html.parser" )
            except:
                time.sleep( 1 )
                continue

            current_horce_data = horce_data_collect( soup )
            print( horce_id, current_horce_data )

            if len( current_horce_data ) == 0 and r == 0:
                print( "restart horce_id:{}".format( horce_id ) )
                driver = lib.driver_restart( driver )
                driver = lib.login( driver )
            else:
                break

        horce_data_storage[horce_id] = current_horce_data
        
    dm.pickle_upload( "horce_data_storage.pickle", horce_data_storage )
    
main()
