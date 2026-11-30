import json
import time
from bs4 import BeautifulSoup
import requests
from tqdm import tqdm

import SekitobaPsql as ps
import SekitobaLibrary as lib
import SekitobaDataManage as dm


def horce_data_collect(soup):
    horce_data_list = []
    index_key_data = {}
    table_tag = soup.findAll("table")

    for table in table_tag:
        class_name = table.get("class")

        if (
            not class_name == None
            and len(class_name) == 2
            and class_name[0] == "db_h_race_results"
            and class_name[1] == "nk_tb_common"
        ):
            th_tag = table.find("thead").findAll("th")
            for i in range(0, len(th_tag)):
                data_key = lib.text_replace(th_tag[i].text)

                if data_key in lib.CHANGE_CURRENT_KEY_DATA:
                    index_key_data[i] = lib.CHANGE_CURRENT_KEY_DATA[data_key]

    tr_tag = soup.findAll("tr")

    for i in range(0, len(tr_tag)):
        td_tag = tr_tag[i].findAll("td")
        if 2 < len(td_tag) and td_tag[3].get("class") != None and td_tag[3].get("class")[0] == "txt_right":
            horce_data = {}
            for r in range(0, len(td_tag)):
                if r in index_key_data:
                    text_data = lib.text_replace(td_tag[r].text)

                    try:
                        horce_data[index_key_data[r]] = float(text_data)
                    except:
                        horce_data[index_key_data[r]] = text_data

            if not len(horce_data) == 0:
                horce_data_list.append(horce_data)

    return horce_data_list


def time_index_collect(soup):
    result = {}
    tr_tag = soup.findAll("tr")

    for i in range(0, len(tr_tag)):
        td_tag = tr_tag[i].findAll("td")

        if 2 < len(td_tag) and td_tag[3].get("class") != None and td_tag[3].get("class")[0] == "txt_right":
            time_index = td_tag[20].text.replace("\n", "").replace(" ", "")
            day_key = td_tag[0].text.replace("\n", "").replace(" ", "")

            try:
                result[day_key] = float(time_index)
            except:
                result[day_key] = 0

    return result


def main():
    time_index_data = dm.pickle_load("time_index_data.pickle")
    horce_id_list = {}
    race_horce_data = ps.RaceHorceData()

    for race_id in tqdm(ps.RaceData().get_all_race_id()):
        current_horce_id_list = race_horce_data.get_horce_id(race_id)

        for horce_id in current_horce_id_list:
            try:
                int(horce_id)
            except:
                continue

            horce_id_list[horce_id] = horce_id

    collect_horce_id_list = []
    horce_id_list = list(horce_id_list.keys())
    horce_data = ps.HorceData()

    for horce_id in tqdm(horce_id_list):
        if not horce_id in time_index_data:
            collect_horce_id_list.append(horce_id)
            continue

        past_data = horce_data.get_past_data(horce_id)

        for current_data in past_data:
            cd = lib.CurrentData(current_data)

            if not cd.race_check():
                continue

            day_key = cd.birthday()

            if not day_key in time_index_data[horce_id]:
                collect_horce_id_list.append(horce_id)
                break

    driver = lib.driver_start()
    driver = lib.login(driver)
    aa = len(collect_horce_id_list)

    for horce_id in collect_horce_id_list:
        print(aa)
        aa -= 1
        lib.dic_append(time_index_data, horce_id, {})
        url = "https://db.netkeiba.com/horse/{}".format(horce_id)

        for i in range(0, 2):
            soup, driver = lib.get_driver_soup(driver, url, netkeiba_login=True)
            current_horce_data = horce_data_collect(soup)

            if len(current_horce_data) == 0:
                print("restart horce_id:{}".format(horce_id))
                lib.wait_proxy(remove=True)
                driver = lib.driver_restart(driver)
                driver = lib.login(driver)
            else:
                time_index_data[horce_id] = time_index_collect(soup)
                horce_data.update_data(
                    "time_index", json.dumps(time_index_data[horce_id], ensure_ascii=False), horce_id
                )
                break


if __name__ == "__main__":
    main()
